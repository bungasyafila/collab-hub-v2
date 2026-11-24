$ErrorActionPreference = 'Stop'
$pptxPath = 'D:\Git\collab-hub-v2\deliverables\Progress_Project_COLLAB_HUB_V2_reviewed.pptx'
$pdfPath = 'D:\Git\collab-hub-v2\deliverables\Progress_Project_COLLAB_HUB_V2_reviewed.pdf'
$powerPoint = $null
$presentation = $null
try {
    $powerPoint = New-Object -ComObject PowerPoint.Application
    $powerPoint.WindowState = 2
    $presentation = $powerPoint.Presentations.Open($pptxPath, 1, 0, 0)
    if ($presentation.Slides.Count -ne 18) { throw "PowerPoint opened $($presentation.Slides.Count) slides, expected 18." }
    $presentation.SaveAs($pdfPath, 32)
    Write-Output "PowerPoint opened 18 slides and exported $pdfPath"
}
finally {
    if ($null -ne $presentation) { $presentation.Close() }
    if ($null -ne $powerPoint) { $powerPoint.Quit() }
}
