# Synthesize a sentence to 16 kHz mono 16-bit WAV — the exact input a local STT lane wants.
# Use it to prove a real audio path when you have no microphone (headless/remote sessions).
#
#   powershell -NoProfile -File synth-speech-wav.ps1 -Text "hey jarvis who is on all the servers" -Out C:/tmp/test.wav
#   powershell -NoProfile -File synth-speech-wav.ps1 -Text "..." -Out C:/tmp/slow.wav -Rate -2
#
# Serve the file from the app's static directory, then decode + transcribe it inside the page
# (see references/headless-ui-verification.md). Assert the WHOLE sentence comes back, not a
# substring: that is what catches a wake-phrase implementation eating the opening words.
param(
  [Parameter(Mandatory = $true)][string]$Text,
  [string]$Out = "test.wav",
  [int]$Rate = 0,                                    # -10..10, negative is slower
  [string]$Voice = ""                                # optional installed voice name
)

Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
if ($Voice) {
  try { $synth.SelectVoice($Voice) } catch { Write-Warning "voice '$Voice' not installed; using the default" }
}
$synth.Rate = $Rate
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
  16000,
  [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
  [System.Speech.AudioFormat.AudioChannel]::Mono)

$dir = Split-Path -Parent $Out
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
$synth.SetOutputToWaveFile($Out, $fmt)
$synth.Speak($Text)
$synth.Dispose()

if (-not (Test-Path $Out)) { Write-Error "no file written to $Out"; exit 1 }
$len = (Get-Item $Out).Length
if ($len -lt 2000) { Write-Error "file is only $len bytes — synthesis failed"; exit 1 }
Write-Output "wrote $Out ($len bytes, 16 kHz mono 16-bit)"
