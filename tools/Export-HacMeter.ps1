#requires -Version 7.2
# Run in a fresh pwsh -NoProfile process. No service, scan, settings or temporary log.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$MeterSource,
    [Parameter(Mandatory)][string]$SessionFile,
    [Parameter(Mandatory)][guid]$Session,
    [Parameter(Mandatory)][guid]$Turn
)
$ErrorActionPreference = 'Stop'
function Read-VerifiedMeterSource([string]$RelativePath, [string]$Expected) {
    $file = Get-Item -LiteralPath (Join-Path $MeterSource $RelativePath)
    $source = [IO.File]::ReadAllText($file.FullName).Replace("`r`n", "`n").Trim()
    $digest = [Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($source))
    if ([Convert]::ToHexString($digest) -ine $Expected) { throw 'Unexpected source.' }
    return $source
}
try {
    # Two files from artllex/CodexMeter d6713de5c5b8921c04e2c3ba2de1cfa89f67c12c.
    $parser = Read-VerifiedMeterSource 'src/Meter/Services/SessionParser.cs' 'feb706a3506db785f7cc6995c9658e585611d921320f4283af583f798139b13f'
    $models = Read-VerifiedMeterSource 'src/Meter/Models/PromptUsage.cs' '8e9fef0043008d55d0c9a5bd7b39117c2299e237a3dd59167ffed5bec5061e34'
    $inputFile = Get-Item -LiteralPath $SessionFile
    if ($inputFile.Extension -ine '.jsonl' -or $inputFile.PSIsContainer -or $inputFile.LinkType) { throw 'Expected a session file.' }
    $code = @"
#nullable enable
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
$parser
$($models.Replace('namespace CodexMeter;', ''))
public static class HacExport
{
    public static string One(string file, string session, string turn)
    {
        var parsed = SessionParser.Parse(file);
        if (parsed.Errors != 0) throw new InvalidDataException();
        var p = parsed.Prompts.Single(t => t.SessionId == session && t.Key == session + ":" + turn);
        return JsonSerializer.Serialize(new {
            p.SessionId, p.Key, p.InputTokens, p.OutputTokens, p.Tokens,
            p.Complete, p.Failed, p.Cancelled, p.Partial
        });
    }
}
"@
    Add-Type -TypeDefinition $code -WarningAction SilentlyContinue
    [CodexMeter.HacExport]::One($inputFile.FullName, $Session.ToString(), $Turn.ToString())
} catch {
    [Console]::Error.WriteLine('Meter export unavailable. Check pinned sources, PowerShell, file and unique turn IDs.')
    exit 1
}
