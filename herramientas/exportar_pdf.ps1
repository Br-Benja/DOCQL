# Abre la memoria en Word, actualiza el índice y los campos, guarda y exporta a PDF.
#   powershell -ExecutionPolicy Bypass -File herramientas/exportar_pdf.ps1 -docx RUTA.docx -pdf RUTA.pdf
param([string]$docx, [string]$pdf)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $doc = $word.Documents.Open($docx)
  $doc.Fields.Update() | Out-Null
  foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
  $doc.Repaginate()
  foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
  foreach ($story in $doc.StoryRanges) {
    $r = $story
    while ($r -ne $null) { $r.Fields.Update() | Out-Null; $r = $r.NextStoryRange }
  }
  foreach ($sec in $doc.Sections) {
    foreach ($f in $sec.Footers) {
      $f.Range.Fields.Update() | Out-Null
      foreach ($shp in $f.Shapes) {
        try { $shp.TextFrame.TextRange.Fields.Update() | Out-Null } catch {}
      }
    }
    foreach ($h in $sec.Headers) { $h.Range.Fields.Update() | Out-Null }
  }
  $doc.Save()
  $doc.ExportAsFixedFormat($pdf, 17)
  Write-Output ("Paginas: " + $doc.ComputeStatistics(2))
  $doc.Close(0)
} finally { $word.Quit() }
