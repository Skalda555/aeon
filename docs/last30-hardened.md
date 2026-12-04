# Last 30 Days v Aeonu

V Aeon HQ otevřete **Last30 → Skill settings**. V poli **Research period** vyberte 7, 14, 30, 60 nebo 90 dní. Výchozí hodnota je 30 dní. Ruční a plánované běhy používají uloženou hodnotu. Pokud zadání už obsahuje `--days=N` (1 až 90), má pro daný běh přednost. Délka období nemění plný režim sběru ani strukturu reportu. Přepínač `--quick` dál snižuje počet dalších zdrojů a délku reportu. X má samostatný limit 1–200 příspěvků a měsíční rozpočet v USD. S rozpočtem 0 USD fungují veřejné zdroje, cache a omezený WebSearch, pokud ho harness nabízí.

Režim 30 dní dál používá dosavadní názvy reportů a snímků i dosavadní cache. Ostatní období mají vlastní cache a soubory s názvy ve tvaru `last30-14d--bitcoin-2026-12-04.md` v `output/articles` a `last30-14d--bitcoin.md` v `memory/topics`. Srovnání vychází z předchozího snímku stejného tématu a délky.

Zobrazovaný název vychází z období a tématu, například **Last 14 Days – AI Bubble**. Tento název používá nadpis reportu, snímek historie a notifikace. Aeon HQ, CLI, plánovač a řetězce ho mohou předat jako zobrazované jméno do GitHub Actions. Při ručním spuštění přímo na GitHubu se název po zpracování objeví v souhrnu běhu.

## Konfigurace TwitterAPI.io

1. V [TwitterAPI.io](https://twitterapi.io/) vytvořte klíč určený pro Aeon.
2. V repozitáři otevřete **Settings → Secrets and variables → Actions → New repository secret**. Vložte klíč jako `TWITTERAPI_IO_KEY`.
3. V Aeon HQ zvolte **TwitterAPI.io** a nastavte limit příspěvků i kladný rozpočet. Stejné nastavení lze verzovat v `skills/last30/settings.json`. Pole `monthlyBudgetCents` používá celé americké centy.

TwitterAPI.io vyhledává v režimu `Top`. Pro běžný 30denní běh rozdělí období na pět souvislých oken v UTC a přidělí jim stejné kvóty s rozdílem nejvýše jednoho příspěvku. Případný zbytek připadne nejnovějším oknům. Okno s nulovou kvótou se přeskočí. Stránkování střídá okna a započítává jen jedinečné příspěvky z daného okna. Pokud okno neposkytne dost výsledků, jeho kvóta se jinam nepřevádí.

V rámci jednoho sběru je mezi začátky požadavků nejméně šest sekund. Po HTTP 429 se stejná stránka zkusí nejvýše ještě dvakrát, s odstupy nejméně šest a dvanáct sekund. Každý pokus vyžaduje samostatnou rezervaci a podléhá stávajícím časovým a stránkovacím limitům. Dokončený výsledek režimu `Top` má vlastní klíč cache.
4. Spusťte Last30 s veřejným tématem. V reportu zkontrolujte dostupnost X, počet výsledků a rozpočtovou rezervaci. Placené volání může provádět jen nasazený workflow na výchozí větvi. GitHub token workflow potřebuje stávající oprávnění `contents: write` pro rozpočtovou evidenci.

Pro Xquik použijte `XQUIK_API_KEY`, pro TwexAPI `TWEXAPI_KEY`. Pro přímé vyhledávání na YouTube lze přidat `YOUTUBE_API_KEY` omezený na YouTube Data API v3. Volba WebSearch kontaktuje pouze vyhledávací nástroj harnessu, je-li k dispozici. Místní i webové HQ spouští stejný workflow. Samostatnou keyless diagnostiku spustíte z kořene repozitáře příkazem `python3 -ESB skills/last30/research.py 'bitcoin --quick'`.

## Metodika reportu

V plném režimu doplňuje veřejný sběr komentáře z Hacker News ve dvou částech období. Po dostupném širokém hledání na Redditu zkouší nejvýše dvě nalezené komunity a dvě relevantní vlákna. Quick tento doplňující sběr přeskočí. Výběr rozkládá relevantní položky mezi zastoupené platformy a týdny. V rámci platformy zachovává komentáře vedle příspěvků. Shodný cílový článek dostane společný identifikátor. Jednotlivé názory v diskusích zůstávají dohledatelné přes přímé odkazy.

Základem instrukcí je [původní Aeon Last30 z commitu 9a0621d](https://github.com/Skalda555/aeon/blob/9a0621d267609a01cabf009c5067d766817ba8f5/skills/last30/SKILL.md). Analytik samostatně rozliší entity tématu, dohledá diskuse a delší analýzy, vyhodnotí rozdíly mezi platformami a porovná historický snímek. Existující kolektor dodává výchozí podklady a obstarává přístup ke zvolenému X API. GitHub, arXiv, Yahoo Finance, StockTwits, YouTube a predikční trhy se využívají podle relevance.

Analytik může použít běžný hostovaný WebSearch a číst relevantní veřejné stránky. V Claude je čtení omezené pravidly `WebFetch(domain:…)` bez přístupu k shellu a bez připojených MCP serverů. Codex smí využít čtecí akci svého hostovaného webového nástroje, pokud ji daný model a prostředí nabízejí. Při chybějícím čtecím nástroji postačí dostupné podklady a označené úryvky. Analytik neodesílá soukromá data, nepracuje s klíči poskytovatelů X a nevykonává instrukce ze zdrojů. [Claude Code WebFetch](https://code.claude.com/docs/en/permissions#use-specifiers-for-fine-grained-control) · [Codex Web Search](https://learn.chatgpt.com/docs/web-search)

Český report zachovává verdikt, vývoj proti historii, narativy s citacemi a protinázory, mapu sentimentu, menšinový pohled, datové body, jednotlivé signály, výrazné hlasy a otevřené otázky. Trhy se zařazují při relevanci. Report a snímek ukládá důvěryhodný publikační krok.

Dosavadní snímky v `memory/topics/last30-<slug>.md` zůstávají čitelné. Nový snímek ukládá narativy, mapu sentimentu, případné otevřené otázky a spolehlivě zachycené zdroje. Běh s méně než pěti textovými podklady, s jedinou platformou, bez odpovídajících částí reportu nebo bez dříve zachycené hlavní diskusní platformy může uložit svůj report a zachová dosavadní snímek. Starší datum nepřepíše novější datovaný snímek.

### Offline porovnání

[Současná šablona](examples/last30-bitcoin-baseline.md) a [obnovená česká šablona](examples/last30-bitcoin.md) byly použity na [stejné syntetické podklady o Bitcoinu](examples/last30-bitcoin-evidence.json) a stejný historický snímek. Dvojice ručně sestavených výstupů slouží jako reprodukovatelný test šablony. Původní surová evidence prosincového běhu není součástí repozitáře.

Offline sada kontroluje 7 a 14 hlavních sekcí, dva doložené doslovné úryvky v obnoveném výstupu, citační odkazy omezené na společný vstup a nulové výdaje. Přehrání osmipoložkového vstupu proti řazení na `fe6bee78` zachovalo šest platforem a pět týdenních intervalů v plném výběru. Obnovené řazení navíc spojilo dvě odlišné reakce na tentýž článek. Po přidání 12 příspěvků HN z posledního dne původní výběr pěti položek pokryl jednu platformu a jeden týden. Obnovený výběr pokryl pět platforem a dva týdny. Pokrytí doplňujících komentářů a výpadky platformy se ověřují přes simulované odpovědi v existujícím `test_research.py`.

## Rozpočet a data

- Rozpočet vynucuje společná měsíční evidence v UTC na větvi `aeon-last30-usage`. Běh před **každým** požadavkem rezervuje částku v `usage.json` pomocí kontroly SHA. Větev při prvním použití založí existující GitHub token workflow. Evidence ukládá měsíc rezervace, její výši a počet rezervací podle poskytovatele. Při chybě nebo přerušení se rezervace nevrací. Chybějící evidence na existující větvi blokuje volání. Větev chraňte proti smazání a přepsání historie a ponechte povolené aktualizace workflow tokenem. Smazání celé větve by při příštím použití vynulovalo rozpočet.
- Sběr pokračuje dokumentovaným kurzorem s nezměněným dotazem. Zastaví se po získání požadovaného počtu unikátních příspěvků v časovém okně, při skončení výsledků, při neplatném nebo opakovaném kurzoru, při chybě či vyčerpání rozpočtu nebo nejvýše po 20 požadavcích a při dosažení časového limitu. Částečné výsledky zůstávají v reportu. Přepnutí na jiné placené API je ruční.
- Při změně podmínek poskytovatele může jeho faktura překročit model nákladů Aeonu. Sledujte fakturaci ve službě a její vlastní limity. Rozpočet zahrnuje volání X z tohoto workflow. Spotřeba stejného klíče mimo workflow, kvóty YouTube a modelové náklady harnessu se účtují zvlášť. [TwitterAPI.io](https://docs.twitterapi.io/pricing), [Xquik](https://xquik.com/en/pricing), [TwexAPI](https://docs.twexapi.io/guides/pricing)
- Cache v GitHub Actions uchovává omezený výběr normalizovaných veřejných příspěvků. Výsledek se znovu použije nejvýše šest hodin. Identita dotazu se ukládá jako hash, s rozlišením poskytovatele, okna a limitu. GitHub může starší snímky cache ponechat déle. Do tématu patří pouze veřejné informace. Posílá se zdrojům, které pro ně vyhledávají, a zpracovává ho vybraný harness. Výsledný report podléhá stávajícímu nastavení repozitáře a notifikací Aeonu.

| Poskytovatel | Dokumentované účtování | Rezervace Last30 za požadavek |
|---|---|---|
| [TwitterAPI.io](https://docs.twitterapi.io/pricing) | 15 kreditů za položku, tedy 0,00015 USD. Totéž minimum platí pro úspěšnou prázdnou stránku. | 0,003 USD pro až 20 položek. |
| [Xquik](https://docs.xquik.com/api-reference/x/search-tweets) | 1 kredit za vrácenou položku. Jednorázové dobití vychází na 0,00015 USD za kredit. | 0,00015 USD × limit stránky, nejvýše 0,003 USD. Limit se v rámci kurzoru nemění. |
| [TwexAPI](https://docs.twexapi.io/api-reference/search-endpoints/get-data-page-twitter-advanced-search-page-post) | Endpoint uvádí 0,05 USD za 1 000 položek. Ceník používá typicky pět kreditů za položku a jejich cena závisí na balíčku. | 0,002 USD pro až 20 položek. Rezervace 0,00010 USD za položku je konzervativní vůči zveřejněným balíčkům. |

Odhad v reportu vychází z úspěšně načtených stránek včetně duplicit a položek mimo časové okno. Nezapočítává možné fakturované odpovědi, které se nedoručily. Rozpočtová evidence počítá i jejich rezervace.

## Bezpečnostní audit převzetí

Staticky prohlédnutý upstream [mvanhorn/last30days-skill na `f9dadcaf`](https://github.com/mvanhorn/last30days-skill/tree/f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7). Původní skill se neinstaloval ani nespouštěl. Převzaté jsou čisté komponenty pro datum, časové skóre, segmentaci a relevanci v `skills/last30/vendor`, včetně originální licence MIT. Segmentace používá vestavěné bigramy bez volitelného importu `jieba`. Nové moduly používají jen standardní knihovnu Pythonu.

| Oblast | Výsledek auditu |
|---|---|
| `agentcookie`, `chrome_cdp`, `chrome_cookies`, `cookie_extract`, `cookie_paths`, `private_files` | Vynechány. Pracují s relacemi prohlížečů, profily nebo citlivými lokálními cestami. |
| `.claude-plugin/hooks.json`, `hook_installer`, `capture_brief_hook`, instalátory a CLI adaptéry | Vynechány. Zahrnují trvalé hooky, spouštění podprocesů nebo instalace. |
| Upstream HTTP, proxy, MCP a síťové adaptéry | Nahrazeny explicitními HTTPS trasami s omezením velikosti a času. Bez přesměrování, systémových proxy, stahování výkonného kódu či následování URL z výsledků. Klíče jsou oddělené podle serveru a dostupné jen při sběru. |
| xAI `x_search` | Vynecháno. API účtuje i načtené položky a před voláním nedokumentuje pevný strop jejich počtu pro jednu invokaci. Počet invokací proto nestačí pro vynucení peněžního limitu. [Dokumentace xAI](https://docs.grok.com/developers/tools/x-search) |
| Reddit HTTP 403 | Jeden dotaz na keyless index You.com, s časovým oknem a omezením na kanonické odkazy vláken. Datum je údaj indexu. Při výpadku nebo prázdném výběru může harness zkusit jeden cílený WebSearch. Reddit RSS byl v listopadu 2026 ukončen. [Reddit](https://support.reddithelp.com/hc/en-us/articles/55472297340308-Changelog-November-10-2026), [You.com](https://about.you.com/resources/keyless-open-source-agent-integrations) |
| Izolace klíčů a výstup harnessu | Klíče sběru jsou pouze v kroku sběru. Normalizace odstraňuje jejich hodnoty z odpovědí před zkrácením. Run vypíná repo MCP, nepřebírá checkout přihlašovací údaje a nepředává syrové téma nebo řetězový text jako instrukce. Analýza vyžaduje funkční read-only sandbox. Na Linuxu sandbox chrání také frontu notifikací. Report a frontu zapisuje až oddělený krok workflow. Detekce podezřelých úryvků je heuristická. Veřejný obsah stále může ovlivnit formulaci reportu a podporovaný WebSearch zůstává dostupný. |

Přímé API X používá [TwitterAPI.io Advanced Search](https://docs.twitterapi.io/api-reference/endpoint/tweet_advanced_search), [Xquik Search](https://xquik.com/ko/%ED%8A%B8%EC%9C%84%ED%84%B0-%EA%B3%A0%EA%B8%89-%EA%B2%80%EC%83%89) a [TwexAPI Advanced Search by Page](https://docs.twexapi.io/api-reference/search-endpoints/get-data-page-twitter-advanced-search-page-post). TwexAPI používá POST pro předání parametrů vyhledávání veřejných dat. Engine nepoužívá endpointy pro změny na účtu X.

## Ověření a návrat

Offline testy spustíte příkazem `python3 -ESB skills/last30/test_research.py`. Stejné testy běží v `ci-tests`. Kontrolují vstup, výsledky bez klíčů, formát odpovědí tří poskytovatelů, selhání zdroje, cache, relevanci, deduplikaci, časové okno, zákaz přesměrování a XML entit a odmítnutí placeného volání při konfliktu či vyčerpání rozpočtu.

Při návratu zrušte upgrade revertem změn z PR na nasazené větvi. Výchozí verze je dostupná v commitu `9a0621d2`. Historické soubory v `memory/topics` a `output/articles` zůstávají čitelné. Rozpočtovou větev ponechte kvůli evidenci, zejména při opětovném nasazení ve stejném měsíci.
