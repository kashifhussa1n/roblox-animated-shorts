# Voice guide

The pipeline only needs audio files; any TTS works. What matters:

1. **Narrator in ONE take.** Paste every narrator beat (in order, without the character lines) into a single TTS request.
   One take keeps the intonation natural. Write numbers as words ("four PM", "twenty-four hours").
2. **Each character line separately** (another voice), one file per line. Expressive engines (ElevenLabs v3, etc.) take
   direction tags like `[sad, very quiet] ...Okay.` - put the tag in the prompt, not in beats.json.
3. List the files in `project.json`:
```json
"voice": {
  "narration": "voice/raw/narration.mp3",
  "clips": { "L:Miks? Miks? Miks?": "voice/raw/lily_knock.mp3", "L:I'm winning!": "voice/raw/lily_win.mp3", "23": "voice/raw/lily_okay.mp3" }
}
```
4. Pitch/tempo per speaker turn adult voices into kids:
   | voice | pitch | tempo | result |
   |---|---|---|---|
   | adult male narrator -> teen narrator | 1.4 | 0.9 | the classic "kid narrator" sound, ~1.26x speed |
   | young adult female -> 8-year-old | 1.3 | 0.88 | |
   | young adult male -> teen friend | 1.12 | 0.95 | |
5. `python pipeline/voice.py <project>` trims every pause to ~0.13 s (breath gate included), transcribes with faster-whisper,
   aligns to the exact script and writes `voice_final.wav`, `words.json` (captions + lip-sync) and `timing.json` (beat windows).
   Check its printout: "matched N/M words" should be > 90 %. Low matches = the audio doesn't follow the script (fix the text or re-generate).

Tested with ElevenLabs (Adam / Jessica / Liam), Kokoro and Piper. A whisper model downloads on first run (small.en, ~460 MB).
