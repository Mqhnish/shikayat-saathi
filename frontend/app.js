/* Shikayat Saathi — front end. No framework; works as an installable PWA on low-end Android. */
(function () {
  const API = (window.SHIKAYAT_CONFIG && window.SHIKAYAT_CONFIG.apiUrl) || '';
  const $ = id => document.getElementById(id);

  const I18N = {
    hi: {
      'hero.title': 'बोलिए। सही जगह शिकायत पहुँचेगी।',
      'hero.lead': 'अपनी भाषा में अपनी समस्या बताइए — हम सही विभाग ढूँढेंगे, पूरी शिकायत लिखेंगे, और बताएँगे कि कहाँ और कैसे दर्ज करनी है।',
      'mic.idle': 'माइक दबाकर बोलना शुरू करें', 'mic.rec': 'सुन रहे हैं… पूरा होने पर फिर दबाएँ', 'mic.denied': 'माइक की अनुमति नहीं मिली — नीचे लिखकर बताइए',
      'type.summary': 'या लिखकर बताइए', 'type.placeholder': 'जैसे: हमारे मोहल्ले में 3 दिन से कचरा नहीं उठा, सेक्टर 12, नोएडा', 'type.send': 'आगे बढ़ें',
      'examples.label': 'उदाहरण:',
      'steps.upload': 'आवाज़ भेजी जा रही है', 'steps.transcribe': 'सुन रहे हैं (Amazon Transcribe)', 'steps.route': 'सही विभाग ढूँढ रहे हैं (Amazon Bedrock)', 'steps.draft': 'शिकायत लिख रहे हैं',
      'common.cancel': 'रद्द करें', 'urgent.title': 'तुरंत करें',
      'result.goesTo': 'यह शिकायत यहाँ जाएगी', 'result.listen': 'सुनें', 'result.fallback': 'नोट: AI सेवा उपलब्ध नहीं थी, इसलिए यह मसौदा नियमों से बना है — विवरण स्वयं भरें।',
      'result.where': 'कहाँ दर्ज करें', 'result.timeline': 'समय-सीमा:', 'result.missing': 'शिकायत पूरी करने के लिए ये बताइए', 'result.refine': 'जवाब जोड़ें और शिकायत सुधारें',
      'result.draft': 'तैयार शिकायत', 'result.copy': 'कॉपी करें', 'result.copied': 'कॉपी हो गई ✓', 'result.print': 'PDF / प्रिंट', 'result.share': 'साझा करें', 'result.caseId': 'केस आईडी:',
      'result.facts': 'हमने जो समझा', 'result.next': 'अगले कदम', 'result.again': 'नई शिकायत',
      'foot.note': 'आपकी आवाज़ 48 घंटे में हट जाती है। हम कोई शिकायत दर्ज नहीं करते — हम आपको सही जगह, पूरी तैयारी के साथ पहुँचाते हैं। आधिकारिक पोर्टल/हेल्पलाइन ही अंतिम स्रोत हैं।',
      'impact.cases': 'शिकायतें रूट की गईं', 'impact.langs': 'भाषाएँ', 'impact.time': 'औसत समय',
      'err.generic': 'कुछ गड़बड़ हुई। कृपया फिर कोशिश करें या लिखकर बताइए।', 'kind.portal': 'पोर्टल', 'kind.helpline': 'हेल्पलाइन', 'kind.fallback': 'आगे बढ़ाएँ',
    },
    en: {
      'hero.title': 'Say it. It reaches the right desk.',
      'hero.lead': 'Describe your problem in your own language. We find the authority that actually handles it, write a complete complaint, and tell you exactly where and how to file it.',
      'mic.idle': 'Press the mic and start speaking', 'mic.rec': 'Listening… press again when done', 'mic.denied': 'Microphone not allowed — type below instead',
      'type.summary': 'Or type it', 'type.placeholder': 'e.g. Garbage has not been collected for 3 days in Sector 12, Noida', 'type.send': 'Continue',
      'examples.label': 'Examples:',
      'steps.upload': 'Uploading your voice', 'steps.transcribe': 'Listening (Amazon Transcribe)', 'steps.route': 'Finding the right authority (Amazon Bedrock)', 'steps.draft': 'Writing your complaint',
      'common.cancel': 'Cancel', 'urgent.title': 'Do this first',
      'result.goesTo': 'This complaint goes to', 'result.listen': 'Listen', 'result.fallback': 'Note: the AI service was unavailable, so this draft was built from rules — fill in the details yourself.',
      'result.where': 'Where to file', 'result.timeline': 'Timeline:', 'result.missing': 'Answer these to complete the complaint', 'result.refine': 'Add answers and improve the draft',
      'result.draft': 'Ready complaint', 'result.copy': 'Copy', 'result.copied': 'Copied ✓', 'result.print': 'PDF / Print', 'result.share': 'Share', 'result.caseId': 'Case ID:',
      'result.facts': 'What we understood', 'result.next': 'Next steps', 'result.again': 'New complaint',
      'foot.note': 'Your audio is deleted within 48 hours. We do not file anything for you — we get you to the right place, fully prepared. Official portals and helplines are the final word.',
      'impact.cases': 'complaints routed', 'impact.langs': 'languages', 'impact.time': 'median time',
      'err.generic': 'Something went wrong. Please try again or type your complaint.', 'kind.portal': 'Portal', 'kind.helpline': 'Helpline', 'kind.fallback': 'Escalate',
    },
  };
  const EXAMPLES = {
    hi1: 'हमारे मोहल्ले में तीन दिन से कचरा नहीं उठा है, सेक्टर 12 नोएडा, स्कूल के पास बदबू फैल रही है',
    hi2: 'कल रात एक आदमी ने बैंक से बोलकर फोन किया और OTP पूछा, मेरे खाते से बीस हज़ार रुपये UPI से कट गए, SBI का खाता है',
    en1: 'My NSP post-matric scholarship for 2025-26 shows approved by the state since September but the money is not credited to my bank account, application id NSP2025XXXX',
    hi3: 'राजीव चौक से मंदिर तक की सड़क पर एक हफ्ते से स्ट्रीट लाइट बंद है, रात में बहुत अंधेरा रहता है, खंभा नंबर 42',
  };
  let uiLang = localStorage.getItem('ss.lang') || 'hi';
  const t = k => (I18N[uiLang][k] ?? I18N.en[k] ?? k);

  function applyLang() {
    document.documentElement.lang = uiLang;
    document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => { el.placeholder = t(el.dataset.i18nPlaceholder); });
    document.querySelectorAll('.lang button').forEach(b => b.classList.toggle('active', b.dataset.lang === uiLang));
    localStorage.setItem('ss.lang', uiLang);
  }
  document.querySelectorAll('.lang button').forEach(b => b.addEventListener('click', () => { uiLang = b.dataset.lang; applyLang(); }));
  applyLang();

  // ---------- screens ----------
  function show(id) { document.querySelectorAll('.screen').forEach(s => s.classList.toggle('active', s.id === id)); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  function step(id, state) { const el = $(id); el.classList.remove('active', 'done'); if (state) el.classList.add(state); }
  function resetSteps() { ['st-upload', 'st-transcribe', 'st-route', 'st-draft'].forEach(s => step(s, null)); $('heard').classList.add('hidden'); }

  // ---------- recording ----------
  let recorder, chunks = [], recording = false, startedAt = 0, timerId;
  const mic = $('mic');
  async function toggleRecord() {
    if (recording) { recorder.stop(); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg'].find(m => MediaRecorder.isTypeSupported(m)) || '';
      recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunks = [];
      recorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      recorder.onstop = () => {
        stream.getTracks().forEach(tr => tr.stop());
        recording = false; clearInterval(timerId);
        mic.classList.remove('recording'); $('timer').classList.add('hidden'); $('micState').textContent = t('mic.idle');
        const blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' });
        if (blob.size < 2000) return;
        runVoice(blob);
      };
      recorder.start(250);
      recording = true; startedAt = Date.now();
      mic.classList.add('recording'); $('timer').classList.remove('hidden'); $('micState').textContent = t('mic.rec');
      timerId = setInterval(() => { const s = Math.floor((Date.now() - startedAt) / 1000); $('timer').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; if (s >= 90) recorder.stop(); }, 250);
    } catch (e) {
      $('micState').textContent = t('mic.denied');
      document.querySelector('.type-instead').open = true;
    }
  }
  mic.addEventListener('click', toggleRecord);

  // ---------- API ----------
  let aborter;
  async function api(path, opts = {}) {
    const r = await fetch(API + path, { ...opts, headers: { 'content-type': 'application/json', ...(opts.headers || {}) }, signal: aborter?.signal });
    if (!r.ok) throw new Error(`${path} → ${r.status}`);
    return r.json();
  }
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  async function runVoice(blob) {
    aborter = new AbortController();
    show('working'); resetSteps(); step('st-upload', 'active');
    try {
      const { upload_url, key } = await api('/upload-url', { method: 'POST', body: JSON.stringify({ content_type: blob.type.split(';')[0] }) });
      const put = await fetch(upload_url, { method: 'PUT', body: blob, headers: { 'content-type': blob.type.split(';')[0] }, signal: aborter.signal });
      if (!put.ok) throw new Error('upload failed ' + put.status);
      step('st-upload', 'done'); step('st-transcribe', 'active');
      const { job } = await api('/transcribe', { method: 'POST', body: JSON.stringify({ key }) });
      let status;
      for (let i = 0; i < 90; i++) {
        await sleep(i < 5 ? 1500 : 2500);
        status = await api('/transcribe/' + job);
        if (status.status === 'completed' || status.status === 'failed') break;
      }
      if (!status || status.status !== 'completed') throw new Error(status?.error || 'transcription timed out');
      step('st-transcribe', 'done');
      $('heard').textContent = '“' + status.transcript + '”'; $('heard').classList.remove('hidden');
      await runDraft(status.transcript, status.language);
    } catch (e) {
      if (e.name === 'AbortError') { show('capture'); return; }
      console.error(e); alert(t('err.generic')); show('capture');
    }
  }

  let current = null;
  async function runDraft(transcript, language, answers, caseId) {
    aborter = aborter || new AbortController();
    show('working'); if (!answers) { step('st-upload', 'done'); step('st-transcribe', 'done'); }
    step('st-route', 'active');
    try {
      const body = { transcript, language: language || (/[ऀ-ॿ]/.test(transcript) ? 'hi' : uiLang), answers, case_id: caseId };
      const res = await api('/draft', { method: 'POST', body: JSON.stringify(body) });
      step('st-route', 'done'); step('st-draft', 'done');
      current = res; render(res); show('result');
      loadImpact();
    } catch (e) {
      if (e.name === 'AbortError') { show('capture'); return; }
      console.error(e); alert(t('err.generic')); show('capture');
    }
  }

  $('sendText').addEventListener('click', () => { const v = $('text').value.trim(); if (v.length > 4) { aborter = new AbortController(); runDraft(v); } });
  document.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => { $('text').value = EXAMPLES[c.dataset.example]; document.querySelector('.type-instead').open = true; $('text').focus(); }));
  $('cancelWork').addEventListener('click', () => { aborter?.abort(); show('capture'); });
  $('again').addEventListener('click', () => { current = null; $('text').value = ''; show('capture'); });

  // ---------- result rendering ----------
  function render(r) {
    const c = r.category;
    $('urgent').classList.toggle('hidden', !r.urgent);
    $('urgentText').textContent = r.urgent ? (r.next_steps[0] || c.channels[0].label) : '';
    $('authority').textContent = c.authority;
    $('summary').textContent = r.summary_user_lang;
    $('fallbackNote').classList.toggle('hidden', !r.fallback);
    const ch = $('channels'); ch.innerHTML = '';
    c.channels.forEach(x => {
      const li = document.createElement('li');
      const kind = document.createElement('span'); kind.className = 'kind'; kind.textContent = t('kind.' + x.type);
      li.appendChild(kind);
      if (x.url) { const a = document.createElement('a'); a.href = x.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = x.label; li.appendChild(a); }
      else { const s = document.createElement('strong'); s.textContent = x.label; li.appendChild(s); }
      if (x.note) { const n = document.createElement('span'); n.className = 'ch-note'; n.textContent = x.note; li.appendChild(n); }
      ch.appendChild(li);
    });
    $('timeline').textContent = c.timeline;
    const form = $('missingForm'); form.innerHTML = '';
    (r.missing_questions || []).forEach((q, i) => {
      const label = document.createElement('label'); label.textContent = q;
      const input = document.createElement('input'); input.name = 'q' + i; input.dataset.q = q; label.appendChild(input); form.appendChild(label);
    });
    $('missingCard').classList.toggle('hidden', !(r.missing_questions || []).length);
    $('complaintEn').textContent = r.complaint_en;
    $('complaintUl').textContent = r.complaint_user_lang || '';
    $('ulTab').textContent = ({ hi: 'हिन्दी', mr: 'मराठी', ta: 'தமிழ்', te: 'తెలుగు', bn: 'বাংলা', gu: 'ગુજરાતી', kn: 'ಕನ್ನಡ', ml: 'മലയാളം', pa: 'ਪੰਜਾਬੀ' })[r.language] || r.language;
    $('ulTab').classList.toggle('hidden', !r.complaint_user_lang || r.language === 'en');
    setTab(r.language !== 'en' && r.complaint_user_lang ? 'ul' : 'en');
    $('caseId').textContent = r.case_id;
    $('elapsed').textContent = r.elapsed_ms ? (r.elapsed_ms / 1000).toFixed(1) + ' s' : '';
    const facts = $('facts'); facts.innerHTML = '';
    facts.previousElementSibling.classList.toggle('hidden', !Object.keys(r.facts || {}).length);
    Object.entries(r.facts || {}).forEach(([k, v]) => { const dt = document.createElement('dt'); dt.textContent = k.replace(/_/g, ' '); const dd = document.createElement('dd'); dd.textContent = v; facts.append(dt, dd); });
    const ns = $('nextSteps'); ns.innerHTML = '';
    (r.next_steps || []).forEach(s => { const li = document.createElement('li'); li.textContent = s; ns.appendChild(li); });
    $('copy').textContent = t('result.copy');
  }
  function setTab(which) {
    document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === which));
    $('complaintEn').classList.toggle('hidden', which !== 'en'); $('complaintUl').classList.toggle('hidden', which !== 'ul');
  }
  document.querySelectorAll('.tabs button').forEach(b => b.addEventListener('click', () => setTab(b.dataset.tab)));

  $('refine').addEventListener('click', () => {
    if (!current) return;
    const answers = {};
    $('missingForm').querySelectorAll('input').forEach(i => { if (i.value.trim()) answers[i.dataset.q] = i.value.trim(); });
    if (!Object.keys(answers).length) return;
    aborter = new AbortController();
    runDraft(current.transcript, current.language, answers, current.case_id);
  });
  $('copy').addEventListener('click', async () => {
    const txt = $('complaintEn').classList.contains('hidden') ? $('complaintUl').textContent : $('complaintEn').textContent;
    try { await navigator.clipboard.writeText(txt); $('copy').textContent = t('result.copied'); setTimeout(() => ($('copy').textContent = t('result.copy')), 2000); } catch { /* ignore */ }
  });
  $('print').addEventListener('click', () => window.print());
  $('share').addEventListener('click', async () => {
    const text = `${current.title}\n${current.category.authority}\n\n${current.complaint_en}`;
    if (navigator.share) { try { await navigator.share({ title: 'Shikayat Saathi', text }); } catch { /* cancelled */ } }
    else { await navigator.clipboard.writeText(text); }
  });
  $('listen').addEventListener('click', async () => {
    if (!current) return;
    $('listen').disabled = true;
    try {
      const r = await api('/speak', { method: 'POST', body: JSON.stringify({ text: current.summary_user_lang + ' ' + (current.next_steps || []).slice(0, 2).join('. '), language: current.language }) });
      const a = new Audio(r.audio_url); a.play(); a.onended = () => ($('listen').disabled = false);
    } catch (e) { console.error(e); $('listen').disabled = false; }
  });

  async function loadImpact() {
    try {
      const s = await api('/stats');
      $('impact').innerHTML = '';
      const add = (n, label) => { const d = document.createElement('div'); const b = document.createElement('b'); b.textContent = n; d.append(b, document.createTextNode(label)); $('impact').appendChild(d); };
      add(s.total, t('impact.cases')); add(Object.keys(s.by_language || {}).length, t('impact.langs')); if (s.median_ms) add((s.median_ms / 1000).toFixed(1) + ' s', t('impact.time'));
    } catch { /* stats are optional */ }
  }
  loadImpact();

  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
})();
