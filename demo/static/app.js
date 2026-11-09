'use strict';

const MAX_REC_SEC = 180;
const MIN_REC_SEC = 10;
const SAMPLE_RATE = 16000;

const QTYPE = {
  self_intro: '자기소개', description: '묘사', routine: '루틴', past_experience: '과거 경험',
  comparison: '비교', roleplay_ask: '롤플레이', roleplay_solve: '롤플레이',
};
const PRON = [['accuracy', '정확도'], ['fluency', '유창성'], ['prosody', '운율']];
const SCORES = [['fluency', '유창성'], ['grammar', '문법'], ['vocabulary', '어휘'], ['task_completion', '과제 수행']];
const METRICS = [
  ['duration_sec', '답변 길이(초)', (v) => v.toFixed(1)],
  ['word_count', '단어 수', (v) => v],
  ['wpm', '분당 단어', (v) => v.toFixed(0)],
  ['pause_ratio', '침묵 비율', (v) => `${Math.round(v * 100)}%`],
  ['long_pause_count', '긴 침묵(2초+)', (v) => v],
  ['filler_count', '필러(um·uh)', (v) => v],
];
const EVIDENCE = {
  wpm: '분당 단어', filler_per_min: '분당 필러', hesitation_count: '머뭇거림(3초+)',
  mattr: '어휘 다양도', fluency: '발음 유창성', duration_sec: '답변 길이',
};
const UPLOAD_ERRORS = {
  unsupported_format: '지원하지 않는 형식이에요. webm, mp4, m4a, wav 파일을 올려 주세요.',
  file_too_large: '파일이 너무 커요. 20MB 이하로 올려 주세요.',
  unknown_question: '질문을 다시 선택해 주세요.',
};
const RERECORD = new Set(['AUDIO_TOO_SHORT', 'NO_SPEECH', 'UNSUPPORTED_FORMAT']);

const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...children);
  return n;
};

const MODEL_KEY = 'opical.models';

const state = {
  questions: [],
  question: null,
  answer: null, // { blob, name }
  runId: 0,
  rec: null,
  models: null, // GET /demo/api/models
  sel: { stt: null, llm: null },
  last: null, // 다시 평가용 { questionId, sttRaw, blob?, name?, sampleId? }
};

// ---------- 모델 선택 ----------

async function loadModels() {
  const m = await (await fetch('/demo/api/models')).json();
  state.models = m;
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(MODEL_KEY)) || {}; } catch { /* 저장소 없음 */ }
  for (const kind of ['stt', 'llm']) {
    const usable = (id) => m[kind].some((o) => o.id === id && o.available !== false);
    state.sel[kind] = usable(saved[kind]) ? saved[kind] : m.defaults[kind];
  }
  $('models-note').textContent = m.verified ? '' : '· 계정 사용 가능 여부를 확인하지 못했어요';
  renderModelGroups();
}

function modelButton(opt, checked, onClick) {
  const b = el('button', { type: 'button' }, opt.label, el('small', { textContent: opt.id }));
  b.setAttribute('role', 'radio');
  b.setAttribute('aria-checked', String(checked));
  b.title = opt.description;
  if (opt.available === false) {
    b.disabled = true;
    b.title = '이 계정에서 사용할 수 없는 모델이에요';
  }
  b.addEventListener('click', onClick);
  return b;
}

function renderModelGroups() {
  for (const kind of ['stt', 'llm']) {
    $(`${kind}-models`).replaceChildren(...state.models[kind].map((o) =>
      modelButton(o, o.id === state.sel[kind], () => selectModel(kind, o.id))));
  }
  const cur = (kind) => state.models[kind].find((o) => o.id === state.sel[kind]);
  $('model-desc').textContent = `받아쓰기: ${cur('stt').description} · 평가: ${cur('llm').description}`;
}

function selectModel(kind, id) {
  state.sel[kind] = id;
  try { localStorage.setItem(MODEL_KEY, JSON.stringify(state.sel)); } catch { /* 무시 */ }
  renderModelGroups();
}

// ---------- 질문 ----------

async function loadQuestions() {
  state.questions = await (await fetch('/demo/api/questions')).json();
  const list = $('questions');
  list.replaceChildren(...state.questions.map((q) => {
    const b = el('button', { type: 'button' }, el('span', { className: 'qtype', textContent: QTYPE[q.type] || q.type }), el('span', { textContent: q.text }));
    b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', () => selectQuestion(q, b));
    return el('li', {}, b);
  }));
}

function selectQuestion(q, button) {
  if (state.rec) return;
  state.question = q;
  state.runId++; // 진행 중인 분석 결과는 무시
  document.querySelectorAll('#questions button').forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
  $('btn-listen').disabled = false;
  $('btn-rec').disabled = false;
  $('file').disabled = false;
  $('rec-hint').textContent = '● 버튼을 눌러 녹음을 시작하세요 (10초 ~ 3분)';
  hide('progress', 'error', 'result');
  updateAnalyzeButton();
}

function speak(text) {
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'en-US';
  const voice = speechSynthesis.getVoices().find((v) => v.lang === 'en-US');
  if (voice) u.voice = voice;
  speechSynthesis.speak(u);
}

// ---------- 녹음 (16kHz 모노 PCM WAV) ----------

async function startRecording() {
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
  } catch {
    setMsg('마이크를 쓸 수 없어요. 파일 업로드나 샘플 결과를 이용해 주세요.');
    return;
  }
  const ctx = new AudioContext({ sampleRate: SAMPLE_RATE });
  await ctx.audioWorklet.addModule('/demo/static/recorder-worklet.js');
  const src = ctx.createMediaStreamSource(stream);
  const node = new AudioWorkletNode(ctx, 'recorder');
  const mute = ctx.createGain();
  mute.gain.value = 0;
  const chunks = [];
  node.port.onmessage = (e) => chunks.push(e.data);
  src.connect(node).connect(mute).connect(ctx.destination);

  const started = performance.now();
  const timer = setInterval(() => {
    const sec = (performance.now() - started) / 1000;
    $('timer').textContent = fmtTime(sec);
    if (sec >= MAX_REC_SEC) stopRecording();
  }, 200);
  state.rec = { ctx, stream, chunks, timer, started };
  setMsg('');
  $('btn-rec').classList.add('recording');
  $('btn-rec').textContent = '■';
  $('btn-rec').setAttribute('aria-label', '녹음 중지');
  $('rec-hint').textContent = '녹음 중… ■ 버튼으로 멈춰요';
  $('btn-analyze').disabled = true;
  $('file').disabled = true;
}

async function stopRecording() {
  const r = state.rec;
  if (!r) return;
  state.rec = null;
  clearInterval(r.timer);
  r.stream.getTracks().forEach((t) => t.stop());
  await r.ctx.close();
  const sec = (performance.now() - r.started) / 1000;
  $('btn-rec').classList.remove('recording');
  $('btn-rec').textContent = '●';
  $('btn-rec').setAttribute('aria-label', '다시 녹음');
  $('file').disabled = false;
  if (sec < MIN_REC_SEC) {
    state.answer = null;
    $('preview').hidden = true;
    $('rec-hint').textContent = '● 버튼으로 다시 녹음하세요';
    setMsg(`답변이 너무 짧아요 (${sec.toFixed(1)}초). 10초 이상 말해 주세요.`);
    updateAnalyzeButton();
    return;
  }
  setAnswer(encodeWav(r.chunks, SAMPLE_RATE), 'recording.wav');
  $('rec-hint').textContent = `녹음 완료 (${fmtTime(sec)}) · ● 버튼으로 다시 녹음`;
}

function encodeWav(chunks, rate) {
  const length = chunks.reduce((n, c) => n + c.length, 0);
  const view = new DataView(new ArrayBuffer(44 + length * 2));
  const str = (o, s) => [...s].forEach((ch, i) => view.setUint8(o + i, ch.charCodeAt(0)));
  str(0, 'RIFF'); view.setUint32(4, 36 + length * 2, true); str(8, 'WAVE');
  str(12, 'fmt '); view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  str(36, 'data'); view.setUint32(40, length * 2, true);
  let o = 44;
  for (const c of chunks) {
    for (let i = 0; i < c.length; i++, o += 2) {
      const s = Math.max(-1, Math.min(1, c[i]));
      view.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }
  }
  return new Blob([view], { type: 'audio/wav' });
}

// ---------- 답변 준비 ----------

function setAnswer(blob, name) {
  state.answer = { blob, name };
  const p = $('preview');
  if (p.src) URL.revokeObjectURL(p.src);
  p.src = URL.createObjectURL(blob);
  p.hidden = false;
  setMsg('');
  updateAnalyzeButton();
}

function onFile(e) {
  const f = e.target.files[0];
  if (!f) return;
  const ext = f.name.split('.').pop().toLowerCase();
  if (!['webm', 'mp4', 'm4a', 'wav'].includes(ext)) return setMsg(UPLOAD_ERRORS.unsupported_format);
  if (f.size > 20 * 1024 * 1024) return setMsg(UPLOAD_ERRORS.file_too_large);
  setAnswer(f, f.name);
  $('rec-hint').textContent = `파일: ${f.name}`;
}

function updateAnalyzeButton() {
  $('btn-analyze').disabled = !(state.question && state.answer && !state.rec);
}

// ---------- 분석 (SSE) ----------

function analyze() {
  if (!state.question || !state.answer) return;
  state.last = { questionId: state.question.id, blob: state.answer.blob, name: state.answer.name };
  runAnalysis({ ...state.last, sttModel: state.sel.stt, llmModel: state.sel.llm });
}

async function reevaluate(llmModel) {
  const last = state.last;
  if (!last || !last.sttRaw) return;
  if (!last.blob && last.sampleId) {
    last.blob = await (await fetch(`/demo/samples/${encodeURIComponent(last.sampleId)}.wav`)).blob();
    last.name = `${last.sampleId}.wav`;
  }
  runAnalysis({ ...last, llmModel });
}

async function runAnalysis(params) {
  const { questionId, blob, name, sttModel, llmModel, sttRaw } = params;
  state.lastParams = params;
  const runId = ++state.runId;
  hide('error', 'result');
  showProgress(null);
  $('btn-analyze').disabled = true;

  const form = new FormData();
  form.append('question_id', questionId);
  form.append('audio', blob, name);
  if (sttModel) form.append('stt_model', sttModel);
  if (llmModel) form.append('llm_model', llmModel);
  if (sttRaw) form.append('stt_raw', JSON.stringify(sttRaw));

  try {
    const res = await fetch('/demo/api/analyze', { method: 'POST', body: form });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      hide('progress');
      setMsg(UPLOAD_ERRORS[body.detail] || '요청을 처리하지 못했어요.');
      return;
    }
    await readEvents(res, (event, data) => {
      if (runId !== state.runId) return;
      if (event === 'stage') showProgress(data.stage, data.reused);
      else if (event === 'result') {
        if (state.last) state.last.sttRaw = data.stt_raw;
        render(data);
      }
      else if (event === 'error') showError({ code: 'INTERNAL', message: data.message });
    });
  } catch {
    if (runId === state.runId) showError({ code: 'INTERNAL', message: '서버에 연결하지 못했어요.' });
  } finally {
    updateAnalyzeButton();
  }
}

async function readEvents(res, onEvent) {
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = '';
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i;
    while ((i = buf.indexOf('\n\n')) >= 0) {
      const block = buf.slice(0, i);
      buf = buf.slice(i + 2);
      let event = 'message';
      let data = '';
      for (const line of block.split('\n')) {
        if (line.startsWith('event:')) event = line.slice(6).trim();
        else if (line.startsWith('data:')) data += line.slice(5).trim();
      }
      onEvent(event, data ? JSON.parse(data) : {});
    }
  }
}

const STAGE_LABEL = { convert: '음성 변환', stt: '받아쓰기', metrics: '지표·등급 계산', llm: 'AI 피드백 생성' };

function showProgress(stage, reused = false) {
  const sec = $('progress');
  const cur = order(stage);
  sec.hidden = false;
  sec.querySelectorAll('li').forEach((li) => {
    const i = order(li.dataset.stage);
    li.classList.toggle('active', i === cur);
    li.classList.toggle('done', cur >= 0 && i < cur);
    if (stage === null) li.textContent = STAGE_LABEL[li.dataset.stage];
    if (reused && li.dataset.stage === 'stt') li.textContent = '받아쓰기 (재사용)';
  });
}
const order = (s) => ['convert', 'stt', 'metrics', 'llm'].indexOf(s);

// ---------- 결과 ----------

function render({ payload, grade_evidence: evidence, sample, models, timings_ms: timings }) {
  hide('progress');
  if (payload.status !== 'done') {
    showError(payload.error);
    return;
  }
  const r = payload.result;
  const pronOn = state.models && state.models.pronunciation_enabled;
  hide('error');
  $('result').hidden = false;
  $('badge-sample').hidden = !sample;
  $('badge-nopron').hidden = Boolean(r.pronunciation);
  $('badge-nopron').textContent = pronOn ? '발음 평가 없음 (예비 받아쓰기)' : '발음 평가 꺼짐';
  renderRunMeta(models || {}, timings || {});

  $('level').textContent = r.evaluation.estimated_level;
  $('evidence').replaceChildren(...(evidence || []).map((e) => {
    const cls = e.passed === null ? 'na' : e.passed ? 'ok' : 'no';
    const mark = e.passed === null ? '–' : e.passed ? '✓' : '✗';
    const actual = e.actual === null ? '없음' : round(e.actual);
    const cond = `${e.op === 'min' ? '≥' : '≤'} ${e.threshold}`;
    return el('li', { className: cls }, el('span', { textContent: `${mark} ${EVIDENCE[e.metric] || e.metric}` }), el('span', { textContent: `${actual} (${cond})` }));
  }));

  const pron = r.pronunciation;
  $('pron').replaceChildren(...(pron
    ? PRON.filter(([k]) => pron[k] !== null && pron[k] !== undefined).map(([k, label]) => {
      const bar = el('div', { className: 'bar' }, el('i'));
      bar.firstChild.style.width = `${pron[k]}%`;
      return el('div', { className: 'bar-row' }, el('span', { textContent: label }), bar, el('b', { textContent: Math.round(pron[k]) }));
    })
    : [el('p', {
      className: 'hint',
      textContent: pronOn
        ? '예비 받아쓰기로 처리되어 발음 평가가 없어요.'
        : '발음 평가(Azure)가 꺼져 있어요. 등급은 발음을 뺀 기준으로 계산했어요.',
    })]));

  $('scores').replaceChildren(...SCORES.map(([k, label]) => {
    const v = r.evaluation.scores[k];
    const d = el('span', { className: 'd', textContent: '●'.repeat(v) }, el('i', { textContent: '●'.repeat(5 - v) }));
    return el('div', { className: 'dot-row' }, el('span', { textContent: `${label} ${v}/5` }), d);
  }));

  $('metrics').replaceChildren(...METRICS.map(([k, label, f]) =>
    el('div', { className: 'tile' }, el('b', { textContent: f(r.metrics[k]) }), el('span', { textContent: label }))));

  $('summary').textContent = r.evaluation.summary;
  $('strengths').replaceChildren(...r.evaluation.strengths.map((t) => el('li', { textContent: t })));
  $('weaknesses').replaceChildren(...r.evaluation.weaknesses.map((t) => el('li', { textContent: t })));
  $('transcript').textContent = r.transcript.text;

  $('corrections-card').hidden = r.corrections.length === 0;
  const CAT = { grammar: '문법', vocabulary: '어휘', expression: '표현' };
  $('corrections').replaceChildren(...r.corrections.map((c) => el('div', { className: 'corr' },
    el('div', {}, el('span', { className: 'chip', textContent: CAT[c.category] }), ' ', el('span', { className: 'o', textContent: c.original })),
    el('div', { className: 'c', textContent: `→ ${c.corrected}` }),
    el('div', { className: 'e', textContent: c.explanation }))));

  $('answer-level').textContent = `${r.model_answer.level} 수준`;
  $('model-answer').textContent = r.model_answer.text;
  $('result').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function renderRunMeta(models, timings) {
  const sec = (ms) => `${(ms / 1000).toFixed(1)}초`;
  const total = Object.values(timings).reduce((a, b) => a + b, 0);
  const sttName = (models.stt || '–').replace(/^openai:/, '');
  const parts = [
    ['받아쓰기', `${sttName}${models.stt_reused ? ' (재사용)' : ''}`],
    ['평가', models.llm || '–'],
  ];
  if (total) parts.push(['소요', `${sec(total)} (받아쓰기 ${sec(timings.stt || 0)} · 평가 ${sec(timings.llm || 0)})`]);
  $('run-meta').replaceChildren(...parts.flatMap(([k, v], i) =>
    [i ? ' · ' : '', `${k} `, el('b', { textContent: v })]));

  const canReeval = Boolean(state.last && state.last.sttRaw && state.models);
  $('reeval-models').closest('.reeval').hidden = !canReeval;
  if (canReeval) {
    $('reeval-models').replaceChildren(...state.models.llm.map((o) =>
      modelButton(o, o.id === models.llm, () => reevaluate(o.id))));
  }
}

function showError(err) {
  hide('progress', 'result');
  $('error').hidden = false;
  $('error-msg').textContent = err.message || '알 수 없는 오류가 발생했어요.';
  const rerecord = RERECORD.has(err.code);
  $('btn-rerecord').hidden = !rerecord;
  $('btn-retry').hidden = rerecord || !state.lastParams;
  $('btn-to-samples').hidden = rerecord;
}

// ---------- 샘플 ----------

async function loadSamples() {
  const samples = await (await fetch('/demo/api/samples')).json();
  if (!samples.length) return;
  $('samples').replaceChildren(...samples.map((s) => {
    const b = el('button', { type: 'button', className: 'ghost', textContent: `${s.label}${s.level ? ` · ${s.level}` : ''}` });
    b.addEventListener('click', () => showSample(s.id));
    return b;
  }));
}

async function showSample(id) {
  state.runId++;
  const data = await (await fetch(`/demo/api/samples/${encodeURIComponent(id)}`)).json();
  state.last = { questionId: data.question_id, sampleId: id, sttRaw: data.stt_raw };
  render(data);
  const a = $('sample-audio');
  a.src = `/demo/samples/${encodeURIComponent(id)}.wav`;
  a.hidden = false;
}

// ---------- 유틸 ----------

function hide(...ids) {
  ids.forEach((id) => { $(id).hidden = true; });
  if (ids.includes('result')) $('sample-audio').hidden = true;
}
const setMsg = (t) => { $('answer-msg').textContent = t; };
const fmtTime = (sec) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')}`;
const round = (v) => (Number.isInteger(v) ? v : Math.round(v * 100) / 100);

// ---------- 시작 ----------

$('btn-listen').addEventListener('click', () => state.question && speak(state.question.text));
$('btn-rec').addEventListener('click', () => (state.rec ? stopRecording() : startRecording()));
$('file').addEventListener('change', onFile);
$('btn-analyze').addEventListener('click', analyze);
$('btn-retry').addEventListener('click', () => state.lastParams && runAnalysis(state.lastParams));
$('btn-rerecord').addEventListener('click', () => { hide('error'); $('btn-rec').focus(); });
$('btn-to-samples').addEventListener('click', () => $('samples').scrollIntoView({ behavior: 'smooth' }));
$('btn-model-listen').addEventListener('click', () => speak($('model-answer').textContent));

loadModels();
loadQuestions();
loadSamples();
