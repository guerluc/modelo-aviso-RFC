Add-Type -TypeDefinition '
using System;
using System.Runtime.InteropServices;

public class Keyboard {
    [DllImport("user32.dll")]
    public static extern void keybd_event(byte bVk, byte bScan, int dwFlags, int dwExtraInfo);
}
'

$VK_SHIFT = 0x10
$KEYEVENTF_KEYUP = 0x0002

# intervalos
$intervaloRFC = 5   # minutos
$intervaloDML = 5   # minutos

# controle
$proximaRFC = (Get-Date).AddMinutes($intervaloRFC)
$proximaDML = (Get-Date).AddMinutes($intervaloDML)

Write-Host "Automação iniciado..."

while ($true) {

    $agora = Get-Date


    # RFC DDL ZAP

    if ($agora -ge $proximaRFC) {

        Write-Host "$(Get-Date -Format 'HH:mm:ss') - Executando RFC..."

        try {
            & "C:\Instalacao\Python\python.exe" `
              "C:\Users\lucguerreiro\Documents\Projetos Python\RFC\avisoZapSimples.py"
        }
        catch {
            Write-Host "Erro RFC: $_"
        }

        $proximaRFC = (Get-Date).AddMinutes($intervaloRFC)
    }


    # DML CHEGOU

    if ($agora -ge $proximaDML) {

        Write-Host "$(Get-Date -Format 'HH:mm:ss') - Executando DML..."

        try {
            & "C:\Instalacao\Python\python.exe" `
              "C:\Users\lucguerreiro\Documents\Projetos Python\RFC\avisaDML.py"
        }
        catch {
            Write-Host "Erro DML: $_"
        }

        $proximaDML = (Get-Date).AddMinutes($intervaloDML)
    }

    
    # Anti idle (SHIFT)
    
    [Keyboard]::keybd_event($VK_SHIFT, 0, 0, 0)
    Start-Sleep -Milliseconds 50
    [Keyboard]::keybd_event($VK_SHIFT, 0, $KEYEVENTF_KEYUP, 0)

    Write-Host "$(Get-Date -Format 'HH:mm:ss') - Shift enviado"

    # checa a cada 30s
    Start-Sleep -Seconds 30
}