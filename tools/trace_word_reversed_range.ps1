# Diagnostic only: run on Windows with Microsoft Word installed.
# Creates an unsaved temporary document, probes the native reversed Range
# arguments, inserts one temporary 1x1 PNG through Range.InlineShapes.AddPicture,
# prints structural offsets only, then closes Word without saving.
$ErrorActionPreference = "Stop"

$word = $null
$document = $null
$field = $null
$fieldResult = $null
$nativeRange = $null
$forwardRange = $null
$inlineShapes = $null
$inlineShape = $null
$selectionRange = $null
$tempRoot = Join-Path $env:TEMP ("emwat-word-range-probe-" + [Guid]::NewGuid().ToString("N"))

function Get-RangeValues {
    param([Parameter(Mandatory = $true)]$RangeObject)
    return [ordered]@{
        Start = [int]$RangeObject.Start
        End = [int]$RangeObject.End
    }
}

try {
    New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null
    $pngPath = Join-Path $tempRoot "probe.png"
    $pngBytes = [Convert]::FromBase64String(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
    )
    [IO.File]::WriteAllBytes($pngPath, $pngBytes)

    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.ScreenUpdating = $false

    $document = $word.Documents.Add()
    $document.Variables.Add("EMWAT_RANGE_PROBE", "SIGNATURE_RESULT_0123456789") | Out-Null

    $prefix = "P" * 128
    $prefixRange = $document.Range(0, 0)
    $prefixRange.InsertAfter($prefix)

    $fieldRange = $document.Range($prefix.Length, $prefix.Length)
    # wdFieldDocVariable = 64. No document is saved and no existing file is opened.
    $field = $document.Fields.Add($fieldRange, 64, "EMWAT_RANGE_PROBE", $false)
    $field.Update() | Out-Null
    $fieldResult = $field.Result
    $n = [int]$fieldResult.End

    $nativeStart = $n + 1
    $nativeEnd = $n - 0x2A
    $nativeRangeError = $null
    $nativeRangeValues = $null
    try {
        $nativeRange = $document.Range($nativeStart, $nativeEnd)
        $nativeRangeValues = Get-RangeValues -RangeObject $nativeRange
    }
    catch {
        $nativeRangeError = $_.Exception.Message
    }

    $forwardStart = $n - 0x2A
    $forwardEnd = $n + 1
    $forwardRangeError = $null
    $forwardRangeValues = $null
    try {
        $forwardRange = $document.Range($forwardStart, $forwardEnd)
        $forwardRangeValues = Get-RangeValues -RangeObject $forwardRange
    }
    catch {
        $forwardRangeError = $_.Exception.Message
    }

    $pictureStart = $null
    $pictureEnd = $null
    $selectionStart = $null
    $selectionEnd = $null
    $pictureError = $null
    if ($null -ne $nativeRange) {
        try {
            $inlineShapes = $nativeRange.InlineShapes
            $missing = [System.Reflection.Missing]::Value
            $inlineShape = $inlineShapes.AddPicture($pngPath, $missing, $missing, $missing)
            $pictureStart = [int]$inlineShape.Range.Start
            $pictureEnd = [int]$inlineShape.Range.End
            $inlineShape.Select()
            $selectionRange = $word.Selection.Range
            $selectionStart = [int]$selectionRange.Start
            $selectionEnd = [int]$selectionRange.End
        }
        catch {
            $pictureError = $_.Exception.Message
        }
    }

    [pscustomobject]@{
        WordVersion = [string]$word.Version
        FieldResultStart = [int]$fieldResult.Start
        FieldResultEnd = $n
        NativeRangeInputStart = $nativeStart
        NativeRangeInputEnd = $nativeEnd
        NativeRange = $nativeRangeValues
        NativeRangeError = $nativeRangeError
        ForwardRangeInputStart = $forwardStart
        ForwardRangeInputEnd = $forwardEnd
        ForwardRange = $forwardRangeValues
        ForwardRangeError = $forwardRangeError
        InsertedInlineShapeStart = $pictureStart
        InsertedInlineShapeEnd = $pictureEnd
        SelectedRangeStart = $selectionStart
        SelectedRangeEnd = $selectionEnd
        InlineShapeCount = [int]$document.InlineShapes.Count
        PictureError = $pictureError
        DocumentSaved = $false
    } | ConvertTo-Json -Depth 4
}
catch {
    [pscustomobject]@{
        ProbeError = $_.Exception.Message
        DocumentSaved = $false
    } | ConvertTo-Json -Depth 3
    exit 1
}
finally {
    if ($null -ne $document) {
        try { $document.Close(0) } catch {}
    }
    if ($null -ne $word) {
        try { $word.Quit(0) } catch {}
    }
    foreach ($comObject in @(
        $selectionRange, $inlineShape, $inlineShapes, $nativeRange,
        $forwardRange, $fieldResult, $field, $document, $word
    )) {
        if ($null -ne $comObject) {
            try {
                if ([Runtime.InteropServices.Marshal]::IsComObject($comObject)) {
                    [Runtime.InteropServices.Marshal]::FinalReleaseComObject($comObject) | Out-Null
                }
            } catch {}
        }
    }
    if (Test-Path -LiteralPath $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
