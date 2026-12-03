# Last 30 Days v Aeonu

V Aeon HQ otevřete **Last 30 Days → Skill settings**. Vyberte zdroj pro X, limit 1–20 příspěvků v reportu a měsíční rozpočet v USD. S rozpočtem 0 USD fungují veřejné zdroje, cache a omezený WebSearch, pokud ho harness nabízí. Identifikátor `last30`, téma, přepínače `--quick` a `--days=N`, plánování a výstupní adresáře jsou stejné jako dříve.

## Konfigurace TwitterAPI.io

1. V [TwitterAPI.io](https://twitterapi.io/) vytvořte klíč určený pro Aeon.
2. V repozitáři otevřete **Settings → Secrets and variables → Actions → New repository secret**. Vložte klíč jako `TWITTERAPI_IO_KEY`.
3. V Aeon HQ zvolte **TwitterAPI.io** a nastavte limit příspěvků i kladný rozpočet. Stejné nastavení lze verzovat v `skills/last30/settings.json`. Pole `monthlyBudgetCents` používá celé americké centy.
4. Spusťte Last30 s veřejným tématem. V reportu zkontrolujte dostupnost X, počet výsledků a rozpočtovou rezervaci. Placené volání může provádět jen nasazený workflow na výchozí větvi. GitHub token workflow potřebuje stávající oprávnění `contents: write` pro rozpočtovou evidenci.

Pro Xquik použijte `XQUIK_API_KEY`, pro TwexAPI `TWEXAPI_KEY`. Pro přímé vyhledávání na YouTube lze přidat `YOUTUBE_API_KEY` omezený na YouTube Data API v3. Volba WebSearch kontaktuje pouze vyhledávací nástroj harnessu, je-li k dispozici. Místní i webové HQ spouští stejný workflow. Samostatnou keyless diagnostiku spustíte z kořene repozitáře příkazem `python3 -ESB skills/last30/research.py 'bitcoin --quick'`.

## Rozpočet a data

- Rozpočet vynucuje společná měsíční evidence v UTC na větvi `aeon-last30-usage`. Běh před placeným dotazem rezervuje částku v `usage.json` pomocí kontroly SHA. Větev při prvním použití založí existující GitHub token workflow. Evidence ukládá měsíc, součet rezervací a počet pokusů podle poskytovatele. Větev chraňte proti smazání a přepsání historie a ponechte povolené aktualizace workflow tokenem. Ztráta větve by při příštím použití vynulovala rozpočet.
- Rezervace na jednu stránku činí 0,003 USD pro TwitterAPI.io, nejvýše 0,003 USD pro Xquik a 0,002 USD pro TwexAPI. Zohledňuje maximální dokumentovaný počet stažených položek a u TwexAPI ponechává prostor pro rozdíly v ceně kreditů. TwitterAPI.io a TwexAPI mohou vrátit až 20 položek i při nižším limitu reportu. Rezervace po chybě nebo přerušení zůstává započítaná. Při chybě zápisu, nulovém rozpočtu nebo vyčerpání limitu pokračují veřejné zdroje. Přepnutí na jiné placené API je ruční.
- Při změně podmínek poskytovatele může jeho faktura překročit model nákladů Aeonu. Sledujte fakturaci ve službě a její vlastní limity. Rozpočet zahrnuje volání X z tohoto workflow. Spotřeba stejného klíče mimo workflow, kvóty YouTube a modelové náklady harnessu se účtují zvlášť. [TwitterAPI.io](https://docs.twitterapi.io/pricing), [Xquik](https://xquik.com/en/pricing), [TwexAPI](https://docs.twexapi.io/guides/pricing)
- Cache v GitHub Actions uchovává omezený výběr normalizovaných veřejných příspěvků. Výsledek se znovu použije nejvýše šest hodin. Identita dotazu se ukládá jako hash, s rozlišením poskytovatele, okna a limitu. GitHub může starší snímky cache ponechat déle. Do tématu patří pouze veřejné informace. Posílá se zdrojům, které pro ně vyhledávají, a zpracovává ho vybraný harness. Výsledný report podléhá stávajícímu nastavení repozitáře a notifikací Aeonu.

## Bezpečnostní audit převzetí

Staticky prohlédnutý upstream [mvanhorn/last30days-skill na `f9dadcaf`](https://github.com/mvanhorn/last30days-skill/tree/f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7). Původní skill se neinstaloval ani nespouštěl. Převzaté jsou čisté komponenty pro datum, časové skóre, segmentaci a relevanci v `skills/last30/vendor`, včetně originální licence MIT. Segmentace používá vestavěné bigramy bez volitelného importu `jieba`. Nové moduly používají jen standardní knihovnu Pythonu.

| Oblast | Výsledek auditu |
|---|---|
| `agentcookie`, `chrome_cdp`, `chrome_cookies`, `cookie_extract`, `cookie_paths`, `private_files` | Vynechány. Pracují s relacemi prohlížečů, profily nebo citlivými lokálními cestami. |
| `.claude-plugin/hooks.json`, `hook_installer`, `capture_brief_hook`, instalátory a CLI adaptéry | Vynechány. Zahrnují trvalé hooky, spouštění podprocesů nebo instalace. |
| Upstream HTTP, proxy, MCP a síťové adaptéry | Nahrazeny explicitními HTTPS trasami s omezením velikosti a času. Bez přesměrování, systémových proxy, stahování výkonného kódu či následování URL z výsledků. Klíče jsou oddělené podle serveru a dostupné jen při sběru. |
| xAI `x_search` | Vynecháno. API účtuje i načtené položky a před voláním nedokumentuje pevný strop jejich počtu pro jednu invokaci. Počet invokací proto nestačí pro vynucení peněžního limitu. [Dokumentace xAI](https://docs.grok.com/developers/tools/x-search) |
| Reddit, Yahoo Finance a StockTwits | Mohou vracet 403, 429 nebo změnit formát. Dostupnost se uvádí v reportu. StockTwits použije symbol ve tvaru `$TSLA` nebo samostatný ticker. |
| Výstup harnessu | Podklady jsou omezená a normalizovaná data. Text zdroje pořád může obsahovat prompt injection. Pokyny reportu zakazují takové instrukce provádět. Je to ochrana na úrovni promptu v existujícím harnessu se zápisem. |

Přímé API X používá [TwitterAPI.io Advanced Search](https://docs.twitterapi.io/api-reference/endpoint/tweet_advanced_search), [Xquik Search](https://xquik.com/ko/%ED%8A%B8%EC%9C%84%ED%84%B0-%EA%B3%A0%EA%B8%89-%EA%B2%80%EC%83%89) a [TwexAPI Advanced Search by Page](https://docs.twexapi.io/api-reference/search-endpoints/get-data-page-twitter-advanced-search-page-post). TwexAPI používá POST pro předání parametrů vyhledávání veřejných dat. Engine nepoužívá endpointy pro změny na účtu X.

## Ověření a návrat

Offline testy spustíte příkazem `python3 -ESB skills/last30/test_research.py`. Stejné testy běží v `ci-tests`. Kontrolují vstup, výsledky bez klíčů, formát odpovědí tří poskytovatelů, selhání zdroje, cache, relevanci, deduplikaci, časové okno, zákaz přesměrování a XML entit a odmítnutí placeného volání při konfliktu či vyčerpání rozpočtu.

Při návratu zrušte upgrade revertem jeho commitu na nasazené větvi. Výchozí verze je dostupná v rodičovském commitu `9a0621d2`. Historické soubory v `memory/topics` a `output/articles` zůstávají čitelné. Rozpočtovou větev ponechte kvůli evidenci, zejména při opětovném nasazení ve stejném měsíci.
