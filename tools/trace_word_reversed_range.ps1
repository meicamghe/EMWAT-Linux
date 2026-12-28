param(
    # Optional runtime value captured from the distinct native XML-interface
    # End-bound path. Without it, the script runs a synthetic control only.
    [Nullable[int]]$ObservedXmlEndBound = $null,
    # Synthetic control offset; NOT asserted to be the native End formula.
    [int]$SyntheticEndOffset = -42
)

# Diagnostic only: run on Windows with Microsoft Word installed.
# Creates an unsaved temporary document and a temporary DOCVARIABLE field.
# The native trace establishes that Field.Result.End + 1 supplies the first
# Range bound. The second bound comes from a distinct XML-interface path whose
# runtime IID/member/value is unresolved. This script therefore never labels
# n-42 as the native End bound: it is used only as a synthetic control unless
# ObservedXmlEndBound is supplied from an independently captured runtime trace.
# No existing document is opened or saved.

$ErrorActionPreference = "Stop"

$word = $null
$document = $null
$field = $null
$fieldResult = $null
$probeRange = $null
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

    $probeStart = $n + 1
    $observedEndWasProvided = $null -ne $ObservedXmlEndBound
    if ($observedEndWasProvided) {
        $probeEnd = [int]$ObservedXmlEndBound
        $probeEndMode = "observed_xml_end_bound"
    }
    else {
        $probeEnd = $n + $SyntheticEndOffset
        $probeEndMode = "synthetic_control_only"
    }

    $probeRangeError = $null
    $probeRangeValues = $null
    try {
        $probeRange = $document.Range($probeStart, $probeEnd)
        $probeRangeValues = Get-RangeValues -RangeObject $probeRange
    }
    catch {
        $probeRangeError = $_.Exception.Message
    }

    # Forward-order control uses the same endpoints only to observe Word's
    # normalization behavior; it is not asserted to be the native call.
    $forwardRangeError = $null
    $forwardRangeValues = $null
    try {
        $low = [Math]::Min($probeStart, $probeEnd)
        $high = [Math]::Max($probeStart, $probeEnd)
        $forwardRange = $document.Range($low, $high)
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
    if ($null -ne $probeRange) {
        try {
            $inlineShapes = $probeRange.InlineShapes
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
        NativeStartBoundFormula = "Field.Result.End + 1"
        ProbeStart = $probeStart
        ProbeEnd = $probeEnd
        ProbeEndMode = $probeEndMode
        NativeEndBoundSource = "distinct XML interface path; not resolved by this synthetic document"
        ProbeRange = $probeRangeValues
        ProbeRangeError = $probeRangeError
        ForwardOrderControl = $forwardRangeValues
        ForwardOrderControlError = $forwardRangeError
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
        $selectionRange, $inlineShape, $inlineShapes, $probeRange,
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
