"""ClearlyDue 2.1.1: fixes applied to the built app (app/index.html). Each replacement must match exactly once."""
import json, re, sys
P = sys.argv[1]
s = open(P, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f'expected {count} match(es), found {n}: {old[:90]!r}')
    s = s.replace(old, new)

# ---------- core ----------
# 1. "Today" is the user's local date, not the UTC date (evenings in the Americas, early mornings in Europe were a day off)
rep("const today = () => (typeof globalThis !== 'undefined' && globalThis.CD_CLOCK) ? globalThis.CD_CLOCK : new Date().toISOString().slice(0, 10);",
    "const today = () => (typeof globalThis !== 'undefined' && globalThis.CD_CLOCK) ? globalThis.CD_CLOCK : (d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()))(new Date());")
# 2. Receipts list the months a payment covered in the same order the ledger settles them
rep("const charges = s.charges.filter(c => c.sid === p.sid).sort((a, b) => (a.due || a.date).localeCompare(b.due || b.date));\n    const pays = s.payments.filter(x => x.sid === p.sid).sort((a, b) => a.date.localeCompare(b.date) || (a.id === pid ? 1 : 0) - (b.id === pid ? 1 : 0));",
    "const charges = s.charges.filter(c => c.sid === p.sid).sort((a, b) => (a.due || a.date).localeCompare(b.due || b.date) || a.date.localeCompare(b.date));\n    const pays = s.payments.filter(x => x.sid === p.sid).sort((a, b) => a.date.localeCompare(b.date));")
rep("const s0 = pos, s1 = pos + c.amount; pos = s1;\n      const a = Math.max(s0, before), b = Math.min(s1, before + p.amount);",
    "const s0 = pos, s1 = pos + Number(c.amount); pos = s1;\n      const a = Math.max(s0, before), b = Math.min(s1, before + Number(p.amount));")
# 3. Amounts restored from older backups may be text: always add them as numbers
rep("return [p.date, st.name || '', st.payer || '', p.amount.toFixed(2), cur, p.method, p.receipt || '', p.note || ''];",
    "return [p.date, st.name || '', st.payer || '', Number(p.amount).toFixed(2), cur, p.method, p.receipt || '', p.note || ''];")
rep("const by = {}; for (const p of pays) by[p.method] = r2((by[p.method] || 0) + p.amount);",
    "const by = {}; for (const p of pays) by[p.method] = r2((by[p.method] || 0) + Number(p.amount));")
rep("received: r2(pays.reduce((t, p) => t + p.amount, 0)), by };", "received: r2(pays.reduce((t, p) => t + Number(p.amount), 0)), by };")
rep("expected: r2(s.charges.filter(c => c.month === ym).reduce((t, c) => t + c.amount, 0))", "expected: r2(s.charges.filter(c => c.month === ym).reduce((t, c) => t + Number(c.amount), 0))")
rep("/* A month paused after its charge was made: drop the charge if nothing was paid against it yet. */",
    "/* A month paused after its charge was made: drop the charge (anything already paid for it becomes credit). */")

# ---------- app ----------
# 4. Signing up with a different email no longer erases the data kept in this browser without asking
rep("""    if (!suForm.terms) e.terms = T('a.err.terms');""",
"""    if (!suForm.terms) e.terms = T('a.err.terms');
    const other = S.acct && S.acct.email && suForm.email && String(S.acct.email).toLowerCase() !== suForm.email.toLowerCase() && (S.students.some(z => !z.sample) || S.payments.some(z => { const t = CD.student(S, z.sid); return !t || !t.sample; }));
    if (!e.email && other && !suForm.replace) { const [u, d] = String(S.acct.email).split('@'); e.email = T('a.err.otherAcct', { hint: u.charAt(0) + '•••@' + d, n: S.students.filter(z => !z.sample).length }); e.other = true; }""")
rep("""    suForm = { name: v('su-name'), email: v('su-email').trim(), prof: v('su-prof'), cc: v('su-cc'), cur: v('su-cur'), terms: (document.getElementById('su-terms') || {}).checked };""",
    """    suForm = { name: v('su-name'), email: v('su-email').trim(), prof: v('su-prof'), cc: v('su-cc'), cur: v('su-cur'), terms: (document.getElementById('su-terms') || {}).checked, replace: (document.getElementById('su-replace') || {}).checked, curTouched: suForm.curTouched };""")
rep("""<div class="row-btns">${btn('signup', T('a.su.btn'), 'btn-primary btn-lg btn-block', 'id="su-btn"')}</div>""",
    """${e.other ? `<div class="fld chk fld-replace"><label><input type="checkbox" id="su-replace"${f.replace ? ' checked' : ''}> <span>${esc(T('a.su.replace'))}</span></label><div class="row-btns">${btn('backup', T('a.set.backup'), 'btn-ghost btn-sm')}<a class="btn btn-ghost btn-sm" href="#login">${esc(T('a.li.btn'))}</a></div></div>` : ''}
<div class="row-btns">${btn('signup', T('a.su.btn'), 'btn-primary btn-lg btn-block', 'id="su-btn"')}</div>""")
rep("if (Object.keys(e).length) { ui.err = e; ui.focus = e.name ? 'su-name' : e.email ? 'su-email' : e.cc ? 'su-cc' : 'su-terms'; render(); return; }",
    "if (Object.keys(e).length) { ui.err = e; ui.focus = e.name ? 'su-name' : e.other ? 'su-replace' : e.email ? 'su-email' : e.cc ? 'su-cc' : 'su-terms'; render(); return; }")
# 5. Default country code from the browser's region (en-US → +1, en-IE → +353 …) instead of the language alone
rep("  const PROFS = ['tutor', 'music', 'language', 'coach', 'trainer', 'other'];",
    """  const CC_BY_REGION = { US: '1', CA: '1', GB: '44', IE: '353', AU: '61', NZ: '64', ES: '34', AD: '376', MX: '52', AR: '54', CO: '57', CL: '56', PE: '51', FR: '33', BE: '32', CH: '41', LU: '352', IT: '39', PT: '351', BR: '55', DE: '49', AT: '43', NL: '31', SG: '65', HK: '852', AE: '971', ZA: '27', IN: '91', SE: '46', NO: '47', DK: '45', PL: '48', JP: '81' };
  const ccGuess = () => { try { for (const l of (navigator.languages || [navigator.language])) { const m = /^([a-z]{2})[-_]([A-Z]{2})\\b/.exec(l || ''); if (m && m[1] === LANG && CC_BY_REGION[m[2]]) return CC_BY_REGION[m[2]]; } } catch (e) { } return CC_BY_LANG[LANG] || '34'; };
  const PROFS = ['tutor', 'music', 'language', 'coach', 'trainer', 'other'];""")
rep("const cc = f.cc != null ? f.cc : ('+' + (CC_BY_LANG[LANG] || '34'));", "const cc = f.cc != null ? f.cc : ('+' + ccGuess());")
for k, v in [("'46': 'SEK'", None)]:
    pass
rep("'27': 'ZAR', '91': 'INR' };", "'27': 'ZAR', '91': 'INR', '46': 'SEK', '47': 'NOK', '45': 'DKK', '48': 'PLN', '81': 'JPY', '352': 'EUR', '376': 'EUR' };")
# 6. Phones: the bottom bar reaches every screen (Summary was missing); short labels
rep("""<nav class="app-bottom" aria-label="${esc(T('a.nav.label'))}">${tabs.slice(0, 2).map(t => `<a href="${t[1]}" class="${cur === t[0] ? 'on' : ''}">${t[2]}<span>${esc(t[3])}</span></a>`).join('')}<a href="#app/add" class="fab" aria-label="${esc(T('a.btn.addStudent'))}">${ICON.plus}</a>${tabs.slice(2, 3).concat([tabs[4]]).map(t => `<a href="${t[1]}" class="${cur === t[0] ? 'on' : ''}">${t[2]}<span>${esc(t[3])}</span></a>`).join('')}</nav>""",
    """<nav class="app-bottom" aria-label="${esc(T('a.nav.label'))}">${tabs.slice(0, 2).map(bottomTab).join('')}<a href="#app/add" class="fab" aria-label="${esc(T('a.btn.addStudent'))}">${ICON.plus}</a>${tabs.slice(2).map(bottomTab).join('')}</nav>""")
rep("  function flashHtml() {",
    """  function bottomTab(t) {
    const on = (ui.view === 'student' || ui.view === 'add' || ui.view === 'edit' ? 'students' : ui.view) === t[0];
    return `<a href="${t[1]}" class="${on ? 'on' : ''}"${on ? ' aria-current="page"' : ''} aria-label="${esc(t[3])}">${t[2]}<span aria-hidden="true">${esc(T('a.nav.' + t[0] + 'S'))}</span></a>`;
  }
  function flashHtml() {""")
rep("case 'signout': S.signedOut = true; save(); ui.sheet = null; location.hash = '#login'; return;",
    "case 'signout': S.signedOut = true; save(); ui.sheet = null; ui.flash = null; location.hash = '#login'; return;")
# 7. "Copy" falls back to the old method when the clipboard is refused (some browsers, insecure contexts)
rep("""    try { navigator.clipboard.writeText(text); } catch (e) {
      const t = document.createElement('textarea'); t.value = text; document.body.appendChild(t); t.select(); try { document.execCommand('copy'); } catch (x) { } t.remove();
    }""",
    """    const old = () => { const t = document.createElement('textarea'); t.value = text; t.setAttribute('readonly', ''); t.style.position = 'fixed'; t.style.opacity = '0'; document.body.appendChild(t); t.select(); try { document.execCommand('copy'); } catch (x) { } t.remove(); };
    try { const p = navigator.clipboard && navigator.clipboard.writeText(text); if (p && p.catch) p.catch(old); else old(); } catch (e) { old(); }""")
# 8. Undo of a payment only gives back its receipt number if no later receipt was issued
rep("undoFn = () => { CD.removePayment(S, p.id); S.seq.receipt = Math.max(0, S.seq.receipt - 1); save(); };",
    "const seqNo = S.seq.receipt; undoFn = () => { CD.removePayment(S, p.id); if (S.seq.receipt === seqNo) S.seq.receipt = Math.max(0, seqNo - 1); save(); };")
# 9. Enter in the lesson sheet saves the lesson
rep("      else if (pre === 'x') { e.preventDefault(); act('saveextra:' + ui.sheet.sid); }",
    "      else if (pre === 'x') { e.preventDefault(); act('saveextra:' + ui.sheet.sid); }\n      else if (pre === 'l' && ui.sheet && ui.sheet.type === 'lesson') { e.preventDefault(); act('savelesson:' + ui.sheet.sid); }")
# 10. Search box: do not redraw in the middle of typing an accented letter or an Asian character (IME)
rep("    if (t.id === 'q') { ui.q = t.value;", "    if (t.id === 'q') { if (e.isComposing) return; ui.q = t.value;")
rep("    root.addEventListener('input', onInput);", "    root.addEventListener('input', onInput);\n    root.addEventListener('compositionend', onInput);")
# 11. Delete a payment and undo: the payment returns with its original receipt
# (already correct: the same object is pushed back)

# ---------- styles ----------
rep(".app-bottom a{display:flex;flex-direction:column;align-items:center;gap:.1em;text-decoration:none;color:var(--muted);font-size:.7rem;font-weight:600;min-width:60px;padding:.2em}",
    ".app-bottom a{display:flex;flex-direction:column;align-items:center;gap:.1em;text-decoration:none;color:var(--muted);font-size:.66rem;font-weight:600;flex:1 1 0;min-width:0;max-width:76px;padding:.2em .1em}.app-bottom a span{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}")
rep(".app-bottom .fab{background:var(--leaf);color:#fff;width:54px;height:54px;border-radius:18px;justify-content:center;margin-top:-22px;box-shadow:var(--sh-2);min-width:0}",
    ".app-bottom .fab{background:var(--leaf);color:#fff;width:52px;height:52px;flex:0 0 52px;border-radius:18px;justify-content:center;margin:-22px .15em 0;box-shadow:var(--sh-2);min-width:0}")
css_add = "@media (max-width:760px){.row-btns .btn,.channels .btn{max-width:100%;white-space:normal;text-align:center}.fld-replace{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:.7em .8em}}"
rep("</style>", css_add + "</style>")

# ---------- texts ----------
start = s.index('window.CD_I18N=') + len('window.CD_I18N=')
end = s.index(';window.CD_LOGO', start)
D = json.loads(s[start:end])
NEW = {
 'a.err.otherAcct': {'en': 'This browser already holds the account of {hint} ({n} students). Sign in with that email, or tick the box below to replace that data.',
   'es': 'Este navegador ya guarda la cuenta de {hint} ({n} alumnos). Inicia sesión con ese correo o marca la casilla de abajo para sustituir esos datos.',
   'ca': 'Aquest navegador ja desa el compte de {hint} ({n} alumnes). Inicia la sessió amb aquest correu o marca la casella de sota per substituir aquestes dades.',
   'fr': 'Ce navigateur contient déjà le compte de {hint} ({n} élèves). Connectez-vous avec cette adresse ou cochez la case ci-dessous pour remplacer ces données.',
   'it': 'Questo browser contiene già l’account di {hint} ({n} studenti). Accedi con quell’e-mail oppure spunta la casella qui sotto per sostituire quei dati.',
   'pt': 'Este navegador já guarda a conta de {hint} ({n} alunos). Inicie sessão com esse email ou marque a caixa abaixo para substituir esses dados.',
   'de': 'In diesem Browser ist bereits das Konto von {hint} gespeichert ({n} Schüler). Melde dich mit dieser E-Mail an oder setze unten das Häkchen, um diese Daten zu ersetzen.'},
 'a.err.otherAcct@app': {'en': 'This app already holds the account of {hint} ({n} students). Sign in with that email, or tick the box below to replace that data.',
   'es': 'Esta app ya guarda la cuenta de {hint} ({n} alumnos). Inicia sesión con ese correo o marca la casilla de abajo para sustituir esos datos.',
   'ca': 'Aquesta app ja desa el compte de {hint} ({n} alumnes). Inicia la sessió amb aquest correu o marca la casella de sota per substituir aquestes dades.',
   'fr': 'Cette appli contient déjà le compte de {hint} ({n} élèves). Connectez-vous avec cette adresse ou cochez la case ci-dessous pour remplacer ces données.',
   'it': 'Questa app contiene già l’account di {hint} ({n} studenti). Accedi con quell’e-mail oppure spunta la casella qui sotto per sostituire quei dati.',
   'pt': 'Esta app já guarda a conta de {hint} ({n} alunos). Inicie sessão com esse email ou marque a caixa abaixo para substituir esses dados.',
   'de': 'In dieser App ist bereits das Konto von {hint} gespeichert ({n} Schüler). Melde dich mit dieser E-Mail an oder setze unten das Häkchen, um diese Daten zu ersetzen.'},
 'a.su.replace': {'en': 'Replace the data saved in this browser. I have downloaded a backup or do not need it.',
   'es': 'Sustituir los datos guardados en este navegador. Ya he descargado una copia o no la necesito.',
   'ca': 'Substituir les dades desades en aquest navegador. Ja he baixat una còpia o no la necessito.',
   'fr': 'Remplacer les données enregistrées dans ce navigateur. J’ai téléchargé une sauvegarde ou je n’en ai pas besoin.',
   'it': 'Sostituisci i dati salvati in questo browser. Ho scaricato un backup o non mi serve.',
   'pt': 'Substituir os dados guardados neste navegador. Já descarreguei uma cópia ou não preciso dela.',
   'de': 'Die in diesem Browser gespeicherten Daten ersetzen. Ich habe eine Sicherungskopie heruntergeladen oder brauche sie nicht.'},
 'a.su.replace@app': {'en': 'Replace the data saved in this app. I have downloaded a backup or do not need it.',
   'es': 'Sustituir los datos guardados en esta app. Ya he descargado una copia o no la necesito.',
   'ca': 'Substituir les dades desades en aquesta app. Ja he baixat una còpia o no la necessito.',
   'fr': 'Remplacer les données enregistrées dans cette appli. J’ai téléchargé une sauvegarde ou je n’en ai pas besoin.',
   'it': 'Sostituisci i dati salvati in questa app. Ho scaricato un backup o non mi serve.',
   'pt': 'Substituir os dados guardados nesta app. Já descarreguei uma cópia ou não preciso dela.',
   'de': 'Die in dieser App gespeicherten Daten ersetzen. Ich habe eine Sicherungskopie heruntergeladen oder brauche sie nicht.'},
 'a.nav.boardS': {'en': 'Month', 'es': 'Mes', 'ca': 'Mes', 'fr': 'Mois', 'it': 'Mese', 'pt': 'Mês', 'de': 'Monat'},
 'a.nav.studentsS': {'en': 'Students', 'es': 'Alumnos', 'ca': 'Alumnes', 'fr': 'Élèves', 'it': 'Studenti', 'pt': 'Alunos', 'de': 'Schüler'},
 'a.nav.matchS': {'en': 'Bank', 'es': 'Banco', 'ca': 'Banc', 'fr': 'Banque', 'it': 'Banca', 'pt': 'Banco', 'de': 'Bank'},
 'a.nav.summaryS': {'en': 'Summary', 'es': 'Resumen', 'ca': 'Resum', 'fr': 'Bilan', 'it': 'Riepilogo', 'pt': 'Resumo', 'de': 'Übersicht'},
 'a.nav.settingsS': {'en': 'Settings', 'es': 'Ajustes', 'ca': 'Ajustos', 'fr': 'Réglages', 'it': 'Opzioni', 'pt': 'Definições', 'de': 'Optionen'},
}
for k, tr in NEW.items():
    for l in D:
        D[l][k] = tr[l]
s = s[:start] + json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + s[end:]

# ---------- version ----------
rep("window.CD_VERSION='2.1.0';", "window.CD_VERSION='2.1.1';")
s = s.replace('content="ClearlyDue 2.1.0"', 'content="ClearlyDue 2.1.1"')
open(P, 'w', encoding='utf-8').write(s)
print('patched', P, len(s))
