# Runs on the computer after the LEGO extension combines root-level modules.
# Standard input/output contain program source; diagnostics go to stderr.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
function Expand-LocalImports {
    param([string]$Source, [System.Collections.Generic.HashSet[string]]$Included)

    # Also expand root modules referenced by platform modules (missions/config).
    $pattern = '(?m)^([\t ]*)from ((?:platform\.)?[A-Za-z_]\w*) import \*[^\S\r\n]*(?:#[^\r\n]*)?(?:\r?\n|$)'
    return [regex]::Replace($Source, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{
        param($match)
        $indent = $match.Groups[1].Value
        $module = $match.Groups[2].Value
        $relativePath = $module.Replace('.', '/') + '.py'
        $helperPath = Join-Path $projectRoot $relativePath
        if (-not (Test-Path -LiteralPath $helperPath -PathType Leaf)) {
            if ($module.StartsWith('platform.')) {
                throw "Missing local module: $relativePath"
            }
            return $match.Value # Leave hub-provided modules intact.
        }
        if (-not $Included.Add($module)) {
            # Keep indented try/except blocks syntactically valid.
            return $indent + "pass # $relativePath already included`n"
        }
        $helperCode = [System.IO.File]::ReadAllText($helperPath)
        $modifiedUtc = (Get-Item -LiteralPath $helperPath).LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + ' UTC'
        $helperCode = $helperCode.Replace('__SOURCE_MODIFIED_UTC__', $modifiedUtc)
        $expanded = Expand-LocalImports -Source $helperCode -Included $Included
        $replacement = "# Begin $relativePath`n" + $expanded.TrimEnd() + "`n# End $relativePath`n"
        return [regex]::Replace($replacement, '(?m)^(?=.)', [System.Text.RegularExpressions.MatchEvaluator]{ param($line) $indent })
    })
}

try {
    $source = [Console]::In.ReadToEnd()
    $included = [System.Collections.Generic.HashSet[string]]::new()
    $source = Expand-LocalImports -Source $source -Included $included
    [Console]::Out.Write($source)
    exit 0
} catch {
    [Console]::Error.WriteLine("Preprocessor failed: " + $_.Exception.Message)
    exit 1
}
