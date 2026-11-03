// Web Speech API 질문 재생 (PRD D3). 모의고사에서는 텍스트를 화면에 표시하지 않는다.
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
