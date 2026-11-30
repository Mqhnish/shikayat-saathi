/* Shikayat Saathi — front end. No framework; works as an installable PWA on low-end Android. */
(function () {
  const API = (window.SHIKAYAT_CONFIG && window.SHIKAYAT_CONFIG.apiUrl) || '';
  const $ = id => document.getElementById(id);

  const I18N = {
    hi: {
      'hero.title': 'बस बोल दीजिए। सही जगह हम बता देंगे।',
      'hero.lead': 'जो परेशानी है, अपनी भाषा में वैसे ही बोलिए जैसे किसी दोस्त को बताते। हम बताएँगे कि ये किसका काम है, पूरी शिकायत लिखकर देंगे, और कहाँ जमा करनी है।',
      'mic.idle': 'दबाइए और बोलिए', 'mic.rec': 'सुन रहे हैं… बोल चुके हों तो फिर दबाइए', 'mic.denied': 'माइक नहीं चल रहा — नीचे लिख दीजिए', 'mic.browser': 'आवाज़ आपके ब्राउज़र में पहचानी जाएगी। भाषा चुनिए, बोलिए, फिर दबाइए।',
      'type.summary': 'या लिख दीजिए', 'type.placeholder': 'जैसे: 3 दिन से हमारी गली में कचरा नहीं उठा, सेक्टर 12, नोएडा', 'type.send': 'आगे चलें',
      'examples.label': 'जैसे',
      'steps.upload': 'आवाज़ भेज रहे हैं', 'steps.transcribe': 'सुन रहे हैं', 'steps.route': 'देख रहे हैं ये किसका काम है', 'steps.draft': 'शिकायत लिख रहे हैं',
      'common.cancel': 'रहने दें', 'urgent.title': 'पहले ये कीजिए',
      'result.goesTo': 'ये शिकायत इनके पास जाएगी', 'result.listen': 'सुनिए', 'result.fallback': 'नियमों से बना मसौदा',
      'result.where': 'शिकायत कहाँ करें', 'result.timeline': 'कितने दिन में', 'result.missing': 'ये बता दें तो शिकायत पूरी हो जाएगी', 'result.refine': 'जोड़ दीजिए',
      'result.blanks': n => `${n} जगह खाली हैं — सीधे पत्र में ही भर दीजिए।`, 'result.noBlanks': 'पत्र तैयार है। कुछ बदलना हो तो सीधे पत्र में बदल दीजिए।',
      'result.draft': 'आपकी शिकायत', 'result.copy': 'कॉपी करें', 'result.copied': 'कॉपी हो गई', 'result.print': 'PDF', 'result.share': 'शेयर करें', 'result.caseId': 'केस',
      'result.facts': 'हमने क्या समझा', 'result.next': 'आगे क्या करें', 'result.again': 'एक और शिकायत',
      'foot.note': 'आवाज़ 2 दिन बाद और सेव की गई शिकायत 30 दिन बाद मिटाने के लिए निर्धारित हैं। शिकायत में आपकी निजी जानकारी हो सकती है। हम आपकी ओर से शिकायत जमा नहीं करते।',
      'impact.cases': 'शिकायतें', 'impact.langs': 'भाषाएँ', 'impact.time': 'औसतन',
      'spec.label': 'कुछ ऐसा मिलेगा', 'spec.to': 'किसके पास', 'spec.where': 'कहाँ', 'spec.within': 'कितने दिन में', 'spec.sla': '12 घंटे',
      'spec.foot': 'English में भी, आपकी भाषा में भी · कॉपी करें, PDF बनाएँ या शेयर करें',
      'how.title': 'कैसे काम करता है', 'how.1t': 'अपनी भाषा में बोलिए', 'how.1': 'हिंदी, मराठी, तमिल, बांग्ला समेत 10 भारतीय भाषाएँ, और English भी। लिखना हो तो वो भी चलेगा।',
      'how.2t': 'सही दफ़्तर', 'how.2': 'हमारी जाँची हुई लिस्ट से — असली पोर्टल, हेल्पलाइन नंबर, और कितने दिन लगते हैं। कुछ भी अंदाज़े से नहीं।',
      'how.3t': 'पूरी शिकायत', 'how.3': 'साफ़-सुथरा पत्र, जो बात छूट गई उसके सवाल, और आगे क्या करना है।',
      'cov.title': 'किन चीज़ों की शिकायत', 'cov.note': '19 तरह की शिकायतें · हर लिंक सरकारी साइट से', 'cov.urgent': 'तुरंत',
      'err.generic': 'कुछ गड़बड़ हो गई। एक बार फिर कोशिश कीजिए, या लिखकर बताइए।', 'kind.portal': 'पोर्टल', 'kind.helpline': 'हेल्पलाइन', 'kind.fallback': 'बात न बने तो',
    },
    en: {
      'hero.title': 'Just say it. We\'ll tell you where it goes.',
      'hero.lead': 'Describe your problem in your own language. We find the authority that actually handles it, write a complete complaint, and tell you exactly where and how to file it.',
      'mic.idle': 'Press to speak', 'mic.rec': 'Listening — press again when done', 'mic.denied': 'Microphone unavailable — type below', 'mic.browser': 'Speech is recognised by your browser. Pick the language, speak, then press again.',
      'type.summary': 'Or write', 'type.placeholder': 'e.g. Garbage has not been collected for 3 days in Sector 12, Noida', 'type.send': 'Continue',
      'examples.label': 'Examples',
      'steps.upload': 'Uploading your voice', 'steps.transcribe': 'Listening', 'steps.route': 'Finding the right authority', 'steps.draft': 'Writing your complaint',
      'common.cancel': 'Cancel', 'urgent.title': 'First',
      'result.goesTo': 'This complaint goes to', 'result.listen': 'Listen', 'result.fallback': 'Rule-based draft',
      'result.where': 'Where to file', 'result.timeline': 'Timeline', 'result.missing': 'To complete the complaint', 'result.refine': 'Add answers',
      'result.blanks': n => `${n} ${n === 1 ? 'blank' : 'blanks'} to fill — type straight into the letter.`, 'result.noBlanks': 'The letter is complete. You can still edit it directly.',
      'result.draft': 'Ready complaint', 'result.copy': 'Copy', 'result.copied': 'Copied', 'result.print': 'PDF', 'result.share': 'Share', 'result.caseId': 'Case',
      'result.facts': 'What we understood', 'result.next': 'Next steps', 'result.again': 'New complaint',
      'foot.note': 'Audio is scheduled for deletion after 2 days and saved complaints after 30 days. Complaint text may contain personal information. We do not file complaints for you. Official channels are the final word.',
      'impact.cases': 'complaints routed', 'impact.langs': 'languages', 'impact.time': 'median time',
      'spec.label': 'Sample — what you get', 'spec.to': 'Authority', 'spec.where': 'File at', 'spec.within': 'Timeline', 'spec.sla': '12 hours',
      'spec.foot': 'English + your language · copy, PDF or share',
      'how.title': 'Three steps', 'how.1t': 'Speak your language', 'how.1': 'Hindi, Marathi, Tamil, Bengali and six more Indian languages, plus English. Typing works too.',
      'how.2t': 'The right desk', 'how.2': 'Matched against a checked list of real portals, helplines and timelines. Nothing made up.',
      'how.3t': 'A complete complaint', 'how.3': 'A formal letter, questions for anything missing, and what to do next.',
      'cov.title': 'What it covers', 'cov.note': '19 categories · every link from an official source', 'cov.urgent': 'urgent',
      'err.generic': 'Something went wrong. Please try again or type your complaint.', 'kind.portal': 'Portal', 'kind.helpline': 'Helpline', 'kind.fallback': 'Escalate',
    },
  };
  const EXAMPLES = {
    hi1: 'हमारे मोहल्ले में तीन दिन से कचरा नहीं उठा है, सेक्टर 12 नोएडा, स्कूल के पास बदबू फैल रही है',
    hi2: 'कल रात एक आदमी ने बैंक से बोलकर फोन किया और OTP पूछा, मेरे खाते से बीस हज़ार रुपये UPI से कट गए, SBI का खाता है',
    en1: 'My NSP post-matric scholarship for 2025-26 shows approved by the state since September but the money is not credited to my bank account, application id NSP2025XXXX',
    hi3: 'राजीव चौक से मंदिर तक की सड़क पर एक हफ्ते से स्ट्रीट लाइट बंद है, रात में बहुत अंधेरा रहता है, खंभा नंबर 42',
  };
  const COVERAGE = [
    ['स्ट्रीट लाइट', 'Street lights', 'Municipal ward office'],
    ['कचरा', 'Garbage collection', 'Ward sanitary inspector'],
    ['पानी', 'Water supply', 'Jal Board / PHED'],
    ['सड़क, गड्ढे', 'Roads & potholes', 'Municipal roads / PWD / NHAI'],
    ['बिजली, बिल', 'Electricity & bills', 'DISCOM → CGRF → Ombudsman'],
    ['सामान, रिफ़ंड', 'Consumer & refunds', 'National Consumer Helpline 1915'],
    ['ऑनलाइन ठगी', 'Online fraud', 'Cyber helpline 1930', true],
    ['चोरी, FIR', 'Theft, FIR', 'Local police station', true],
    ['स्कॉलरशिप', 'Scholarships', 'NSP nodal officers'],
    ['कॉलेज, हॉस्टल', 'College & hostel', 'SGRC → UGC / AICTE'],
    ['ट्रेन', 'Train travel', 'Rail Madad 139'],
    ['बैंक, UPI', 'Banks & UPI', 'Bank → RBI Ombudsman'],
    ['राशन', 'Ration / PDS', 'District food office'],
    ['पेंशन, सरकारी योजना', 'Pensions & schemes', 'Scheme office / CPGRAMS'],
    ['RTI से जानकारी', 'Information (RTI)', 'Public Information Officer'],
    ['ट्रैफ़िक चालान', 'Traffic challans', 'e-Challan → Virtual Courts'],
    ['बीमा क्लेम', 'Insurance claims', 'Insurer → Bima Bharosa → Ombudsman'],
    ['मोबाइल, इंटरनेट', 'Mobile & internet', 'Operator → Appellate Authority (198)'],
    ['बाकी सरकारी दफ़्तर', 'Any other department', 'CPGRAMS'],
  ];
  function renderCoverage() {
    $('coverage').innerHTML = COVERAGE.map(([hi, en, who, urgent]) =>
      `<li><span class="cov-name">${uiLang === 'hi' ? hi : en}${urgent ? ` <span class="cov-urgent">${t('cov.urgent')}</span>` : ''}</span><span class="cov-who">${who}</span></li>`).join('');
  }
  let uiLang = localStorage.getItem('ss.lang') || 'hi';
  const t = k => (I18N[uiLang][k] ?? I18N.en[k] ?? k);

  function applyLang() {
    document.documentElement.lang = uiLang;
    document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => { el.placeholder = t(el.dataset.i18nPlaceholder); });
    document.querySelectorAll('.lang button').forEach(b => b.classList.toggle('active', b.dataset.lang === uiLang));
    localStorage.setItem('ss.lang', uiLang);
    renderCoverage();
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
  // When the AWS account cannot use Transcribe (GET /transcribe/health), fall back to the browser's own
  // speech recognition. The recognised text goes into the box and through the normal /draft flow.
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let voiceMode = 'aws', rec, heardText = '', stoppedByUser = false;
  function startTimer() {
    recording = true; startedAt = Date.now();
    mic.classList.add('recording'); $('timer').classList.remove('hidden'); $('micState').textContent = t('mic.rec');
    timerId = setInterval(() => { const s = Math.floor((Date.now() - startedAt) / 1000); $('timer').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; if (s >= 90) (voiceMode === 'browser' ? rec.stop() : recorder.stop()); }, 250);
  }
  function stopTimer() {
    recording = false; clearInterval(timerId);
    mic.classList.remove('recording'); $('timer').classList.add('hidden'); $('micState').textContent = t('mic.idle');
  }
  function toggleBrowserSpeech() {
    if (recording) { stoppedByUser = true; rec.stop(); return; }
    rec = new SR();
    rec.lang = $('speechLang').value; rec.continuous = true; rec.interimResults = true;
    heardText = ''; stoppedByUser = false;
    rec.onresult = e => {
      let interim = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) heardText += e.results[i][0].transcript + ' '; else interim += e.results[i][0].transcript;
      }
      $('text').value = (heardText + interim).trim();
    };
    rec.onerror = e => { if (e.error === 'not-allowed' || e.error === 'service-not-allowed') { stoppedByUser = false; $('micState').textContent = t('mic.denied'); } };
    rec.onend = () => {
      const userStopped = stoppedByUser;
      stopTimer();
      const text = $('text').value.trim();
      // Submit only when the person pressed stop; if the browser ended on silence, leave the text to review or continue.
      if (userStopped && text.length > 4) { aborter = new AbortController(); runDraft(text, rec.lang.split('-')[0]); }
    };
    rec.start();
    startTimer();
  }
  if (API) api('/transcribe/health').then(s => {
    if (!s || s.available !== false) return;
    if (SR) {
      voiceMode = 'browser';
      $('speechLang').value = uiLang === 'en' ? 'en-IN' : 'hi-IN';
      $('speechLang').classList.remove('hidden');
      $('voiceNote').textContent = t('mic.browser'); $('voiceNote').classList.remove('hidden');
    } else {
      mic.disabled = true; $('micState').textContent = t('mic.denied');
    }
  }).catch(() => {});

  async function toggleRecord() {
    if (voiceMode === 'browser') { toggleBrowserSpeech(); return; }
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
      $('text').focus();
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
      const headers = caseId && current?.case_token ? { 'x-case-token': current.case_token } : {};
      const res = await api('/draft', { method: 'POST', headers, body: JSON.stringify(body) });
      step('st-route', 'done'); step('st-draft', 'done');
      current = res; render(res); show('result');
      loadImpact();
    } catch (e) {
      if (e.name === 'AbortError') { show('capture'); return; }
      console.error(e); alert(t('err.generic')); show('capture');
    }
  }

  $('sendText').addEventListener('click', () => { const v = $('text').value.trim(); if (v.length > 4) { aborter = new AbortController(); runDraft(v); } });
  document.querySelectorAll('[data-example]').forEach(c => c.addEventListener('click', () => { $('text').value = EXAMPLES[c.dataset.example]; $('text').focus(); }));
  $('cancelWork').addEventListener('click', () => { aborter?.abort(); show('capture'); });
  $('again').addEventListener('click', () => { current = null; $('text').value = ''; show('capture'); });

  // ---------- result rendering ----------
  function render(r) {
    const c = r.category;
    $('urgent').classList.toggle('hidden', !c.urgent);
    $('urgentText').textContent = c.urgent ? c.channels[0].label : '';
    // One authority as the headline; any others ("A; B; C") as a short list under it.
    const parts = String(c.authority || '').split(/;\s*/).map(x => x.trim()).filter(Boolean).map(cap);
    $('authority').textContent = parts[0] || '';
    const more = $('authorityMore'); more.innerHTML = '';
    parts.slice(1).forEach(x => { const li = document.createElement('li'); li.textContent = x; more.appendChild(li); });
    more.classList.toggle('hidden', parts.length < 2);
    // The rule-based summary only restates the authority; show a summary only when it adds something.
    const sum = r.summary_user_lang || '';
    $('summary').textContent = sum;
    $('summary').classList.toggle('hidden', !sum || parts.some(x => sum.includes(x)) || sum.includes(c.authority));
    $('fallbackNote').classList.toggle('hidden', !r.fallback);
    $('listen').disabled = !['hi', 'en'].includes(r.language) || Boolean(r.demo);
    $('listen').title = ['hi', 'en'].includes(r.language) ? '' : 'Speech playback is available in Hindi and English only';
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
      const label = document.createElement('label'); label.textContent = cap(q.replace(/\?+$/, '?'));
      const input = document.createElement('input'); input.name = 'q' + i; input.dataset.q = q; label.appendChild(input); form.appendChild(label);
    });
    $('missingCard').classList.toggle('hidden', !(r.missing_questions || []).length);
    letterInto($('complaintEn'), r.complaint_en);
    letterInto($('complaintUl'), r.complaint_user_lang || '');
    const blanks = (r.complaint_en.match(/\[[^\]\n]+\]/g) || []).length;
    $('blankHint').textContent = blanks ? t('result.blanks')(blanks) : t('result.noBlanks');
    $('blankHint').classList.remove('hidden');
    $('ulTab').textContent = ({ hi: 'हिंदी', mr: 'मराठी', ta: 'தமிழ்', te: 'తెలుగు', bn: 'বাংলা', gu: 'ગુજરાતી', kn: 'ಕನ್ನಡ', ml: 'മലയാളം', pa: 'ਪੰਜਾਬੀ' })[r.language] || r.language;
    $('ulTab').classList.toggle('hidden', !r.complaint_user_lang || r.language === 'en');
    document.querySelector('.tabs').classList.toggle('hidden', !r.complaint_user_lang || r.language === 'en');
    setTab(r.language !== 'en' && r.complaint_user_lang ? 'ul' : 'en');
    $('caseId').textContent = String(r.case_id || '').slice(0, 6).toUpperCase(); $('caseId').title = r.case_id || '';
    $('elapsed').textContent = r.elapsed_ms ? (r.elapsed_ms / 1000).toFixed(1) + ' s' : '';
    const facts = $('facts'); facts.innerHTML = '';
    facts.previousElementSibling.classList.toggle('hidden', !Object.keys(r.facts || {}).length);
    Object.entries(r.facts || {}).forEach(([k, v]) => { const dt = document.createElement('dt'); dt.textContent = k.replace(/_/g, ' '); const dd = document.createElement('dd'); dd.textContent = v; facts.append(dt, dd); });
    const ns = $('nextSteps'); ns.innerHTML = '';
    const chLabels = new Set(c.channels.map(x => x.label));
    const steps = (r.next_steps || []).filter(s => !chLabels.has(s));
    steps.forEach(s => { const li = document.createElement('li'); li.textContent = s; ns.appendChild(li); });
    ns.previousElementSibling.classList.toggle('hidden', !steps.length);
    $('facts').closest('.block').classList.toggle('hidden', !steps.length && !Object.keys(r.facts || {}).length);
    $('copy').textContent = t('result.copy');
  }
  // The letter: one line per row, [blanks] highlighted, Subject bold. Editable in place; copy reads innerText.
  const cap = x => x ? x[0].toUpperCase() + x.slice(1) : x;
  const esc = x => x.replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[ch]);
  function letterInto(el, text) {
    el.innerHTML = text.split('\n').map(line => {
      // "Label: [label]" shows the label's own casing in the blank ("NSP application ID: [NSP application ID]").
      const norm = x => x.toLowerCase().replace(/\?+$/, '').trim();
      const tidy = line.replace(/\?+:\s/, ': ').replace(/^([^:\[]+):\s*\[([^\]]+)\]$/, (m, l, x) => norm(l) === norm(x) ? `${l}: [${l.replace(/\?+$/, '')}]` : m).replace(/\[([^\]]+)\]/g, (m, x) => `[${cap(x.replace(/\?+$/, ''))}]`);
      let h = esc(tidy).replace(/\[([^\]]+)\]/g, '<mark class="blank">[$1]</mark>');
      if (/^(Subject|विषय)\s*:/.test(line)) h = `<strong>${h}</strong>`;
      else if (/^(Details|Enclosures|I request you to)\s*:\s*$/.test(line)) h = `<span class="head">${h}</span>`;
      return line.trim() ? `<div>${h}</div>` : '<div><br></div>';
    }).join('');
  }
  // Once a blank is typed over, drop its highlight and update the count.
  ['complaintEn', 'complaintUl'].forEach(id => $(id).addEventListener('input', () => {
    $(id).querySelectorAll('mark.blank').forEach(m => { if (!/^\[[^\]]+\]$/.test(m.textContent)) m.replaceWith(...m.childNodes); });
    const n = $(id).querySelectorAll('mark.blank').length;
    $('blankHint').textContent = n ? t('result.blanks')(n) : t('result.noBlanks');
  }));
  function setTab(which) {
    document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === which));
    $('complaintEn').classList.toggle('hidden', which !== 'en'); $('complaintUl').classList.toggle('hidden', which !== 'ul');
  }
  document.querySelectorAll('.tabs button').forEach(b => b.addEventListener('click', () => setTab(b.dataset.tab)));

  $('refine').addEventListener('click', () => {
    if (!current) return;
    const answers = { ...(current.answers || {}) };
    $('missingForm').querySelectorAll('input').forEach(i => { if (i.value.trim()) answers[i.dataset.q] = i.value.trim(); });
    if (!Object.keys(answers).length) return;
    aborter = new AbortController();
    runDraft(current.transcript, current.language, answers, current.case_saved ? current.case_id : undefined);
  });
  $('copy').addEventListener('click', async () => {
    const txt = $('complaintEn').classList.contains('hidden') ? $('complaintUl').innerText : $('complaintEn').innerText;
    try { await navigator.clipboard.writeText(txt); $('copy').textContent = t('result.copied'); setTimeout(() => ($('copy').textContent = t('result.copy')), 2000); } catch { /* ignore */ }
  });
  $('print').addEventListener('click', () => window.print());
  $('share').addEventListener('click', async () => {
    const text = $('complaintEn').classList.contains('hidden') ? $('complaintUl').innerText : $('complaintEn').innerText;
    if (navigator.share) { try { await navigator.share({ title: 'Shikayat Saathi', text }); } catch { /* cancelled */ } }
    else { await navigator.clipboard.writeText(text); }
  });
  $('listen').addEventListener('click', async () => {
    if (!current) return;
    $('listen').disabled = true;
    try {
      const r = await api('/speak', { method: 'POST', body: JSON.stringify({ text: current.summary_user_lang + ' ' + (current.next_steps || []).slice(0, 2).join('. '), language: current.language }) });
      const a = new Audio(r.audio_url);
      a.onended = a.onerror = () => ($('listen').disabled = false);
      await a.play();
    } catch (e) { console.error(e); $('listen').disabled = true; $('listen').title = 'Speech is unavailable. Try again with a new draft.'; }
  });

  async function loadImpact() {
    try {
      const s = await api('/stats');
      const langs = Object.keys(s.by_language || {}).length;
      $('impact').textContent = s.total ? `${s.total} ${t('impact.cases')} · ${langs} ${t('impact.langs')}${s.median_ms ? ' · ' + t('impact.time') + ' ' + (s.median_ms / 1000).toFixed(1) + ' s' : ''}` : '';
    } catch { /* stats are optional */ }
  }
  loadImpact();

  // Only the local development server exposes this endpoint; deployed AWS uses config.js.
  if (!API) fetch('/status').then(r => r.ok ? r.json() : null).then(s => {
    if (!s?.demo) return;
    const banner = $('demoNote');
    banner.textContent = s.mode === 'real-draft'
      ? 'Local preview: AWS drafting enabled; microphone transcription and speech playback are mocked. Use typed text.'
      : 'Local demo: rule-based drafting, no AWS calls. Voice and speech playback are unavailable. Use typed text.';
    banner.classList.remove('hidden');
    mic.disabled = true;
    mic.title = 'Voice testing requires the deployed AWS app';
  }).catch(() => {});

  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
})();
