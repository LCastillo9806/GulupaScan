# Monitor del entrenamiento de GulupaScan v2 (se actualiza cada 5 s; cerrar la ventana para salir)
$R = 'C:\Users\lab22\gulupa_v2'
$Host.UI.RawUI.WindowTitle = 'GulupaScan v2 - entrenamiento'
while ($true) {
    Clear-Host
    Write-Host "=== GulupaScan v2 :: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" -ForegroundColor Cyan
    Write-Host "`n--- Cola (ultimos eventos) ---" -ForegroundColor Yellow
    Get-Content "$R\cola.log" -Tail 8
    $ini = Select-String -Path "$R\cola.log" -Pattern 'INICIO (\S+)' | Select-Object -Last 1
    if ($ini) {
        $n = $ini.Matches[0].Groups[1].Value
        Write-Host "`n--- Modelo actual: $n ---" -ForegroundColor Yellow
        $log = "$R\logs\$n.log"
        if (Test-Path $log) {
            $txt = [IO.File]::ReadAllText($log) -replace "`e\[[0-9;]*[A-Za-z]", ''
            $ult = ($txt -split "[`r`n]+" | Where-Object { $_.Trim() -ne '' } | Select-Object -Last 1)
            Write-Host $ult
        }
        $tune = "$R\runs\$n\tune_results.ndjson"
        if (Test-Path $tune) {
            $t = Get-Content $tune | Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json } | ForEach-Object {
                [pscustomobject]@{ iter = $_.iteration; fitness = $_.fitness; lr0 = $_.hyperparameters.lr0; box = $_.hyperparameters.box;
                                   cls = $_.hyperparameters.cls; scale = $_.hyperparameters.scale; mosaic = $_.hyperparameters.mosaic;
                                   copy_paste = $_.hyperparameters.copy_paste; degrees = $_.hyperparameters.degrees } }
            $t = @($t)
            Write-Host "`n--- Ajuste de hiperparametros: $($t.Count) de 30 variantes terminadas (~12 min c/u) ---" -ForegroundColor Yellow
            $mejor = $t | Sort-Object fitness -Descending | Select-Object -First 1
            Write-Host ("Mejor fitness (mAP50-95 caja + mascara, validacion): {0:N4} en la variante {1}" -f $mejor.fitness, $mejor.iter) -ForegroundColor Green
            $t | Select-Object -Last 6 | Format-Table -AutoSize | Out-String | Write-Host
        }
        $csv = "$R\runs\$n\results.csv"
        if (Test-Path $csv) {
            Write-Host "`n--- Ultimas epocas (results.csv) ---" -ForegroundColor Yellow
            $d = Import-Csv $csv | ForEach-Object { $o = [ordered]@{}; $_.PSObject.Properties | ForEach-Object { $o[$_.Name.Trim()] = $_.Value.Trim() }; [pscustomobject]$o }
            $cols = @('epoch', 'metrics/mAP50(M)', 'metrics/mAP50-95(M)', 'metrics/mAP50(B)', 'metrics/accuracy_top1', 'val/seg_loss', 'val/loss') | Where-Object { $d[0].PSObject.Properties.Name -contains $_ }
            $d | Select-Object -Last 6 | Format-Table $cols -AutoSize | Out-String | Write-Host
        }
    }
    Write-Host "--- GPU ---" -ForegroundColor Yellow
    nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu --format=csv,noheader
    Start-Sleep 5
}
