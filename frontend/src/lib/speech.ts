// 브라우저 음성으로 질문 읽기. 질문 음성 파일(audio_url)이 없는 문항에만 쓰는 예비 수단
export function findEnglishVoice(voices: SpeechSynthesisVoice[]): SpeechSynthesisVoice | null {
  return voices.find((v) => v.lang === 'en-US') ?? voices.find((v) => v.lang.startsWith('en')) ?? null
}

export function speak(text: string, onEnd: () => void): () => void {
  const u = new SpeechSynthesisUtterance(text)
  u.lang = 'en-US'
  const voice = findEnglishVoice(window.speechSynthesis.getVoices())
  if (voice) u.voice = voice
  u.onend = onEnd
  window.speechSynthesis.speak(u)
  return () => window.speechSynthesis.cancel()
}
