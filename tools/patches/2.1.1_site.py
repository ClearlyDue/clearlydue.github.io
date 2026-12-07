"""ClearlyDue 2.1.1 website fixes: correct Mac instructions (macOS 15 removed right-click → Open), Terminal installer, version 2.1.1."""
import pathlib, re, sys
ROOT = pathlib.Path(sys.argv[1])
CMD_X = 'xattr -dr com.apple.quarantine /Applications/ClearlyDue.app'
CMD_I = 'curl -fsSL https://clearlydue.com/install/mac.sh | bash'
T = {
 'download': ('en', "macOS asks once before it opens an app that Apple has not notarised yet. Apple-notarised versions will follow once the company is registered.",
   "If your Mac says “ClearlyDue Not Opened” or that it “is damaged”",
   ["Drag ClearlyDue into Applications, open it once and close the message.",
    "Open System Settings → Privacy &amp; Security, scroll down and choose “Open Anyway” next to ClearlyDue, then enter your Mac password. (Right-click → Open no longer works on macOS 15 and later.)",
    "If the message says the app “is damaged”, open Terminal and run:"],
   "Or install it with one command in Terminal. It downloads the same file, checks it and opens the app:",
   "Prefer not to install anything? In Safari, open clearlydue.com/app and choose File → Add to Dock (macOS 14 or later)."),
 'es/descargar': ('es', "macOS pide permiso una vez antes de abrir una app que Apple aún no ha notarizado. Las versiones notarizadas por Apple llegarán cuando la empresa esté registrada.",
   "Si el Mac dice «No se ha abierto ClearlyDue» o que «está dañada»",
   ["Arrastra ClearlyDue a Aplicaciones, ábrela una vez y cierra el aviso.",
    "Abre Ajustes del Sistema → Privacidad y seguridad, baja hasta el final y pulsa «Abrir igualmente» junto a ClearlyDue; confirma con la contraseña del Mac. (Desde macOS 15 ya no sirve clic derecho → Abrir).",
    "Si el aviso dice que la app «está dañada», abre Terminal y ejecuta:"],
   "O instálala con un solo comando en Terminal. Descarga el mismo archivo, lo comprueba y abre la app:",
   "¿Prefieres no instalar nada? En Safari abre clearlydue.com/app y elige Archivo → Añadir al Dock (macOS 14 o posterior)."),
 'ca/descarregar': ('ca', "El macOS demana permís una vegada abans d’obrir una app que Apple encara no ha notaritzat. Les versions notaritzades per Apple arribaran quan l’empresa estigui registrada.",
   "Si el Mac diu «No s’ha obert ClearlyDue» o que «està malmesa»",
   ["Arrossega ClearlyDue a Aplicacions, obre-la una vegada i tanca l’avís.",
    "Obre Configuració del Sistema → Privadesa i seguretat, baixa fins al final i fes clic a «Obre igualment» al costat de ClearlyDue; confirma-ho amb la contrasenya del Mac. (Des del macOS 15 ja no funciona clic dret → Obre).",
    "Si l’avís diu que l’app «està malmesa», obre el Terminal i executa:"],
   "O instal·la-la amb una sola ordre al Terminal. Baixa el mateix fitxer, el comprova i obre l’app:",
   "Prefereixes no instal·lar res? Al Safari obre clearlydue.com/app i tria Fitxer → Afegeix al Dock (macOS 14 o posterior)."),
 'fr/telecharger': ('fr', "macOS demande une autorisation la première fois pour une app qu’Apple n’a pas encore notarisée. Des versions notarisées par Apple suivront une fois la société enregistrée.",
   "Si le Mac indique « ClearlyDue n’a pas été ouvert » ou que l’app « est endommagée »",
   ["Glissez ClearlyDue dans Applications, ouvrez-la une fois et fermez le message.",
    "Ouvrez Réglages Système → Confidentialité et sécurité, faites défiler vers le bas et cliquez sur « Ouvrir quand même » à côté de ClearlyDue, puis saisissez le mot de passe du Mac. (Depuis macOS 15, clic droit → Ouvrir ne fonctionne plus.)",
    "Si le message indique que l’app « est endommagée », ouvrez Terminal et exécutez :"],
   "Ou installez-la avec une seule commande dans Terminal. Elle télécharge le même fichier, le vérifie et ouvre l’app :",
   "Vous préférez ne rien installer ? Dans Safari, ouvrez clearlydue.com/app et choisissez Fichier → Ajouter au Dock (macOS 14 ou ultérieur)."),
 'it/scarica': ('it', "macOS chiede il permesso la prima volta per un’app che Apple non ha ancora notarizzato. Le versioni notarizzate da Apple arriveranno quando la società sarà registrata.",
   "Se il Mac dice «ClearlyDue non è stato aperto» o che l’app «è danneggiata»",
   ["Trascina ClearlyDue in Applicazioni, aprila una volta e chiudi il messaggio.",
    "Apri Impostazioni di Sistema → Privacy e sicurezza, scorri in fondo e fai clic su «Apri comunque» accanto a ClearlyDue, poi inserisci la password del Mac. (Da macOS 15 clic destro → Apri non funziona più.)",
    "Se il messaggio dice che l’app «è danneggiata», apri il Terminale ed esegui:"],
   "Oppure installala con un solo comando nel Terminale. Scarica lo stesso file, lo controlla e apre l’app:",
   "Preferisci non installare nulla? In Safari apri clearlydue.com/app e scegli File → Aggiungi al Dock (macOS 14 o successivo)."),
 'pt/transferir': ('pt', "O macOS pede autorização uma vez antes de abrir uma app que a Apple ainda não notarizou. As versões notarizadas pela Apple chegam quando a empresa estiver registada.",
   "Se o Mac disser «ClearlyDue não foi aberta» ou que a app «está danificada»",
   ["Arraste o ClearlyDue para Aplicações, abra-o uma vez e feche o aviso.",
    "Abra Definições do Sistema → Privacidade e segurança, desça até ao fim e clique em «Abrir mesmo assim» junto a ClearlyDue; confirme com a palavra-passe do Mac. (Desde o macOS 15, clique direito → Abrir já não funciona.)",
    "Se o aviso disser que a app «está danificada», abra o Terminal e execute:"],
   "Ou instale-a com um só comando no Terminal. Descarrega o mesmo ficheiro, verifica-o e abre a app:",
   "Prefere não instalar nada? No Safari abra clearlydue.com/app e escolha Ficheiro → Adicionar à Dock (macOS 14 ou posterior)."),
 'de/herunterladen': ('de', "macOS fragt einmal nach, bevor es eine App öffnet, die Apple noch nicht notarisiert hat. Von Apple notarisierte Versionen folgen, sobald das Unternehmen gegründet ist.",
   "Wenn dein Mac „ClearlyDue wurde nicht geöffnet“ oder „ist beschädigt“ meldet",
   ["Zieh ClearlyDue in den Ordner Programme, öffne es einmal und schließ die Meldung.",
    "Öffne Systemeinstellungen → Datenschutz &amp; Sicherheit, scroll nach unten und klick neben ClearlyDue auf „Dennoch öffnen“; bestätige mit deinem Mac-Passwort. (Ab macOS 15 funktioniert Rechtsklick → Öffnen nicht mehr.)",
    "Wenn die Meldung sagt, die App sei „beschädigt“, öffne das Terminal und führe aus:"],
   "Oder installiere sie mit einem Befehl im Terminal. Er lädt dieselbe Datei, prüft sie und öffnet die App:",
   "Lieber nichts installieren? Öffne clearlydue.com/app in Safari und wähle Ablage → Zum Dock hinzufügen (ab macOS 14)."),
}
CSS = ('.mac-help{margin:.8em 0 0;font-size:.86rem;color:var(--muted)}.mac-help summary{cursor:pointer;color:var(--ink);font-weight:600}'
       '.mac-help ol{margin:.6em 0 .4em 1.2em;padding:0}.mac-help li{margin:.3em 0}.mac-help p{margin:.6em 0 0}'
       '.mac-help code.cmd{display:block;font:.8rem/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-all;'
       'background:var(--mint);color:var(--ink);border-radius:10px;padding:.55em .75em;margin:.4em 0;user-select:all;-webkit-user-select:all}')
for path, (lang, note, summ, steps, inst, web) in T.items():
    f = ROOT / path / 'index.html'
    s = f.read_text(encoding='utf-8')
    i = s.index('id="dl-mac"'); j = s.index('id="dl-windows"', i)
    seg = s[i:j]
    m = re.search(r'<p class="note">.*?</p>', seg)
    assert m, path
    block = (f'<p class="note">{note}</p><details class="mac-help"><summary>{summ}</summary><ol>'
             + ''.join(f'<li>{x}</li>' for x in steps[:2]) + f'<li>{steps[2]}<code class="cmd">{CMD_X}</code></li></ol>'
             f'<p>{inst}</p><code class="cmd">{CMD_I}</code><p>{web}</p></details>')
    seg2 = seg[:m.start()] + block + seg[m.end():]
    s = s[:i] + seg2 + s[j:]
    assert s.count('</style>') >= 1
    s = s.replace('</style>', CSS + '</style>', 1)
    f.write_text(s, encoding='utf-8')
    print('mac help', path)
# version 2.1.1 everywhere it is shown
n = 0
for f in ROOT.rglob('*.html'):
    if '.git' in f.parts: continue
    s = f.read_text(encoding='utf-8'); s2 = s.replace('ClearlyDue 2.1.0', 'ClearlyDue 2.1.1').replace('2.1.0', '2.1.1')
    if s2 != s: f.write_text(s2, encoding='utf-8'); n += 1
sw = ROOT / 'sw.js'; t = sw.read_text(); sw.write_text(t.replace('2.1.0', '2.1.1'))
print('version updated in', n, 'pages + sw.js')
