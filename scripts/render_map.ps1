# Adds title, legend, scale bar and notes to the rasters written by map_sp1b.py.
# Uses System.Drawing (Windows); no Python imaging dependency.
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

foreach ($specFile in Get-ChildItem -LiteralPath $Folder -Filter *.json) {
    $name = $specFile.BaseName
    $spec = Get-Content -LiteralPath $specFile.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
    $raster = [System.Drawing.Image]::FromFile((Join-Path $Folder "$name.raster.png"))
    $top = 60
    $foot = 40 + 26 * $spec.notes.Count
    $canvas = New-Object System.Drawing.Bitmap ($raster.Width + 470), ($raster.Height + $top + $foot)
    $g = [System.Drawing.Graphics]::FromImage($canvas)
    $g.Clear([System.Drawing.Color]::White)
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
    $g.DrawImage($raster, 0, $top, $raster.Width, $raster.Height)
    $black = [System.Drawing.Brushes]::Black
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::Black), 3
    $big = New-Object System.Drawing.Font 'Arial', 24, ([System.Drawing.FontStyle]::Bold)
    $text = New-Object System.Drawing.Font 'Arial', 17
    $g.DrawString($spec.title, $big, $black, 14, 14)

    $x = $raster.Width + 14
    $y = $top + 10
    foreach ($item in $spec.legend) {
        $colour = [System.Drawing.Color]::FromArgb($item.rgb[0], $item.rgb[1], $item.rgb[2])
        $brush = New-Object System.Drawing.SolidBrush $colour
        $g.FillRectangle($brush, $x, $y + 4, 26, 18)
        $g.DrawRectangle([System.Drawing.Pens]::Gray, $x, $y + 4, 26, 18)
        $box = New-Object System.Drawing.RectangleF ($x + 36), $y, 405, 60
        $g.DrawString($item.label, $text, $black, $box)
        $size = $g.MeasureString($item.label, $text, 405)
        $y += [Math]::Max(34, [int]$size.Height + 8)
    }

    $px = $spec.replan[0]
    $py = $spec.replan[1] + $top
    $g.DrawString('REPLAN', $big, $black, $px + 12, $py - 12)

    $bar = $spec.pixels_per_100_km
    $sy = $raster.Height + $top - 30
    $g.DrawLine($pen, 40, $sy, 40 + $bar, $sy)
    $g.DrawLine($pen, 40, $sy - 8, 40, $sy + 8)
    $g.DrawLine($pen, 40 + $bar, $sy - 8, 40 + $bar, $sy + 8)
    $g.DrawString('100 km', $text, $black, 40 + $bar + 8, $sy - 14)

    $ny = $raster.Height + $top + 10
    foreach ($note in $spec.notes) {
        $g.DrawString($note, $text, $black, 14, $ny)
        $ny += 26
    }

    $canvas.Save((Join-Path $Folder "$name.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $canvas.Dispose(); $raster.Dispose()
    Remove-Item -LiteralPath (Join-Path $Folder "$name.raster.png"), $specFile.FullName -Confirm:$false
    Write-Output "$name.png"
}
