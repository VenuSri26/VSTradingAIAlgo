# Reproduce the research batch

From the checkout with its existing Windows desktop environment and private weekly archive. The optional PyArrow library was already staged locally. Use a trusted installed copy if the local library is absent. No Kite session is used.

```powershell
Set-Location backend
$python = "../.desktop/venv/Scripts/python.exe"
$env:PYTHONPATH = (Resolve-Path data/weekly-hf/.lib).Path
foreach ($spread in 5,10,20) {
  & $python -B -m app.quant_archive data/weekly-hf $spread
  if ($LASTEXITCODE) { throw "Replay failed" }
}
& $python -B -m app.quant_archive data/weekly-hf 10 --sensitivity
if ($LASTEXITCODE) { throw "Sensitivity failed" }
& $python -B -m app.quant_study data/weekly-hf
```

Run serially. Preserve original Parquet inputs and local index history. Regenerate all four intermediates after code or input changes. The study checks date alignment, scenario labels and matching source digests. Inspect missing dates before comparing. Only the latest report is displayed. Never commit local datasets or ledgers.
