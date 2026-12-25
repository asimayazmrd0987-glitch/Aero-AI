$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Speech
$info = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() | Where-Object { $_.Culture.Name -eq 'en-US' } | Select-Object -First 1
if (-not $info) { throw 'Missing English US speech recognition' }
$engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new($info)
try {
    $phrases = [string[]]@('Hello Arrow', 'Open YouTube', 'Open Documents', 'Hello', 'Open Google Chrome', 'Open Chrome', 'Open Notepad', 'Open Calculator', 'Open Notepad and write a meeting agenda', 'Open my Downloads folder', 'Organize my Downloads folder', 'Open demo downloads', 'Organize demo downloads', 'Undo demo downloads', 'Undo downloads', 'Search YouTube for Excel tutorials', 'Explain what is on my screen', 'Explain this error message', 'What time is it')
    $builder = [System.Speech.Recognition.GrammarBuilder]::new()
    $builder.Culture = $info.Culture
    $builder.Append([System.Speech.Recognition.Choices]::new($phrases))
    $engine.LoadGrammar([System.Speech.Recognition.Grammar]::new($builder))
    try { $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new()) } catch {}
    $engine.SetInputToDefaultAudioDevice()
    $result = $engine.Recognize([TimeSpan]::FromSeconds(10))
    @{heard=[string]$result.Text; confidence=[double]$result.Confidence} | ConvertTo-Json -Compress
} finally { $engine.Dispose() }
