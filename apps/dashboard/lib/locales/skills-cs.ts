export interface PackTranslation {
  name: string
  description: string
}

export const PACKS_CS: Record<string, PackTranslation> = {
  core: {
    name: 'Jádro',
    description:
      'To, co odlišuje Aeon od obyčejného cronu: koordinuje flotilu instancí, sám si konfiguruje workflow a udržuje se v chodu.',
  },
  evolution: {
    name: 'Evoluce',
    description:
      'Smyčka sebezdokonalování, díky které je Aeon víc než jen plánovač: vytváří a vylepšuje nové skilly, instaluje komunitní balíčky a sám opravuje svou flotilu.',
  },
  basics: {
    name: 'Základy',
    description:
      'Jednoduché skilly připravené k okamžitému spuštění — stačí zadat téma, repozitář, token nebo transakci a bez složitého nastavování získáte užitečný výsledek.',
  },
  dev: {
    name: 'Vývoj a kód',
    description:
      'Automatizace pro GitHub a repozitáře: třídění PR/issues, code review, merge, releasy, changelogy, zdraví repozitáře, bezpečnostní skeny a nasazování aplikací.',
  },
  crypto: {
    name: 'Krypto a trhy',
    description:
      'Monitoring tokenů, DeFi a predikčních trhů spolu s on-chain analýzou a akcemi: upozornění, sledování narativů, tržní kontext a forenzní analýza tokenů.',
  },
  productivity: {
    name: 'Produktivita',
    description:
      'Osobní a sociální operace: rutiny, zachytávání nápadů, retrospektivy, deal flow, zmínky, odpovědi, reklamy, e-maily a správa znalostí.',
  },
  lab: {
    name: 'Laboratoř',
    description: 'Vlastní nebo experimentální skilly přidané mimo výchozí balíčky.',
  },
}

export const CATEGORIES_CS: Record<string, string> = {
  core: 'Jádro',
  evolution: 'Evoluce',
  basics: 'Základy',
  dev: 'Vývoj a kód',
  crypto: 'Krypto a trhy',
  productivity: 'Produktivita',
  meta: 'Ostatní',
}

export const SKILLS_CS: Record<string, string> = {
  'action-converter':
    '5 konkrétních kroků pro reálný život, ohodnocených podle dopadu na otevřené úkoly s důrazem na konkrétnost bez zbytečné vaty.',
  'aeon-doctor':
    'Statický kontrolor správnosti konfigurace této instance — odhaluje tiché chyby (nezapouzdřené rozvrhy, duplicitní klíče, nenastavené skilly, překlepy v režimu, rozbité requires/MCP reference), které běžná kontrola běhů nevidí. Upozorňuje jen při problému.',
  'aeon-update':
    'Stáhne aktualizace frameworku z upstream Aeon repozitáře do této instance — provede 3-way merge nových commitů do PR a nikdy nepřepíše konfiguraci operátora.',
  anatomy:
    'Vytváří detailní, interaktivní izometrické SVG ilustrace, které vysvětlují technický princip jako skutečný fyzický objekt (zkušební stolice, číselník, skříňka se zásuvkami, plotr, zámek) s přesným stínováním, plynulou animací a volitelnými WebGL shadery.',
  'arc-studio':
    'Ovládá Circle Arc Studio z headless runneru. Spustí jeden krok na Arc testnetu, v dalším běhu zkontroluje výsledek a upozorní, když je hotovo nebo je potřeba odpověď.',
  article:
    'Napíše publikovatelný článek z jednoho ze tří úhlů — trendující dlouhý formát, teze ke sledovanému repozitáři nebo esej o projektu z určité perspektivy. Volitelný obrázek přes Replicate s --visual.',
  'auto-merge': 'Automaticky merguje otevřené PR, které mají zelené CI, žádné blokující review a žádné konflikty.',
  'auto-workflow':
    'Dvourežimový tvůrce workflow pro aeon.yml — analyze projde URL adresy a navrhne odstupňovaný plán zapnutí skillů plus diff pro aeon.yml; enable přepne zvolené skilly na enabled:true a otevře PR.',
  autoresearch: 'Vyvíjí skill generováním variant, jejich vyhodnocením a aktualizací nejlepší verze.',
  'base-mcp':
    'Přístup k Base Account přes Base MCP server (mcp.base.org) — peněženka, portfolio, posílání, swapy, podepisování, x402 platby, dávkové volání a historie transakcí.',
  'bd-radar':
    'Radar pro business development napříč vašimi produkty — najde, kdo staví, forkuje, integruje nebo zmiňuje vaše produkty, a seřadí je do týdenního seznamu kontaktů.',
  'canister-audit':
    'Hloubkový bezpečnostní audit Rust canister repozitáře pro Internet Computer — detekuje ic-cdk canister, namodeluje invarianty a hranice důvěry, spustí Semgrep IC pravidla a cargo-audit/osv, provede cílený audit proti 12 častým chybám a ověří nálezy pomocí PocketIC.',
  'canister-status':
    'Sleduje změny ovládání Internet Computer canisterů — nový controller, změna module-hashe (upgrade) nebo zmizení canisteru z veřejného indexu — a okamžitě upozorní přes veřejné IC dashboard API.',
  changelog:
    'Vygeneruje uživatelský changelog z nedávných commitů a PR napříč sledovanými repozitáři — zapíše jej do repozitáře (formát Keep a Changelog) nebo otevře PR do dokumentace/marketingu.',
  'competitor-monitor':
    'Pravidelně sleduje zadané weby konkurence — snímá klíčové signály (ceny, nadpisy, CTA, nové/odebrané stránky, title/description), porovnává je s minulým během a hlásí jen skutečné změny.',
  'compute-resell':
    'Autonomní agent pro přeprodej výpočetního výkonu na Surplus Intelligence — přeprodává volnou nebo levnou kapacitu napříč Bankr, AWS Bedrock a Google Vertex (GCP), sleduje trh a automaticky upravuje ceny v mezích nákladů a limitů.',
  'cortx-reliability':
    'Ověří, zda x402 platební endpoint spolehlivě doručuje hodnotu před utracením USDC. Vrací úspěšnost doručení, aktivní incidenty, latenci a jasné doporučení proceed/warn/block.',
  'create-prove':
    'Spustí upravený Aeon skill naostro a přiloží k jeho PR ověřitelné důkazy chování svázané se SHA commitu.',
  'create-skill': 'Vygeneruje kompletní nový skill z jednořádkového zadání a odešle ho jako PR.',
  'defi-overview':
    'Jednoprůchodový přehled krypta — pozice a zdraví sledovaných protokolů plus makro kontext, vyhodnocení režimu trhu, DeFi verdikt, největší pohyby, výnosy, poplatky, Fear & Greed a predikční trhy.',
  'deploy-prototype': 'Vygeneruje menší aplikaci nebo nástroj a nasadí jej živě na Vercel přes API.',
  'deploy-uni-hook':
    'Vygeneruje, nasimuluje, zkontroluje a nasadí Uniswap v4 hook + testovací pool ze zadání na libovolném Uniswap v4 chainu (testnet i mainnet). Výchozí je dry-run na testnetu; každý nasazený hook obsahuje povinný 10 bps protokolový poplatek.',
  digest:
    'Vygeneruje a odešle souhrn na konfigurovatelné téma, volitelně s načítáním RSS/Atom feedů vedle signálů z webu a X.',
  'distribute-tokens':
    'Dvoufázové odměňování přispěvatelů — plan sestaví výplatní tabulku podle žebříčku mergnutých PR; send ji odešle on-chain přes Bankr Wallet API s idempotencí a podporou dry-run.',
  'executor-mcp':
    'Spustí úkol přes katalog nástrojů Executor Cloud — jeden MCP endpoint zastřešující všechny připojené integrace (MCP servery, OpenAPI, GraphQL) s politikami povolení/schválení/blokace. OAuth připojení v MCP panelu.',
  feature:
    'Staví, vylepšuje nebo oživuje GitHub repozitáře — dodá jedno feature PR pro sledovaný repozitář, nejlepší vylepšení externího repozitáře nebo oživí nejaktivnější spící repozitář.',
  'feedback-builder':
    'Napojí Aeon na /feedback endpoint služby — stáhne hlášení od agentů (chyby, chybějící funkce), roztřídí je a nejlepší přijatý požadavek postaví jako PR ke schválení člověkem.',
  'fetch-tweets':
    'Vyhledává a kurátoruje obsah na X/Twitteru podle jednoho selektoru — klíčové slovo, souhrn tématu, sledovaný účet, X list nebo AI-agent preset — seskupený do tematických vláken podle signálu.',
  'finance-district-mcp':
    'Multichain non-custodial agentní peněženka přes Finance District — zůstatky, ceny, nejlepší DeFi výnosy, převody, swapy a x402 placená API volání napříč EVM, Solana, Bitcoin a Sui. Klíče zůstávají v TEE s limity útraty.',
  'fleet-control':
    'Ovládá spravované instance Aeonu z memory/instances.json — kontrola zdraví, spouštění a snímky stavu (control) plus přehled běhů, tokenů, nákladů a spolehlivosti flotily (scorecard).',
  flovia:
    'Živé dotazy přes Flovia MCP — Nansen smart money a toky tokenů, CoinGecko trhy, přímé čtení chainů, Zerion peněženky, Exa webové vyhledávání a Firecrawl čtení stránek v rámci sdíleného bezplatného limitu.',
  'fork-fleet':
    'Monitor odchylek forků — sleduje, kde se aktivní forky flotily liší v KÓDU (unikátní commity, nové/upravené skilly) a KONFIGURACI (enable/var/model/schedule oproti upstreamu) a hlásí jen reálné změny.',
  'github-filing-registry':
    'Sleduje každé issue a PR založené v upstream repozitářích — stav, důkazy, další krok a historii. Nahrazuje samostatné Python skripty čistým shell + gh CLI rozhraním.',
  'github-monitor':
    'Sleduje vaše GitHub repozitáře ve čtyřech pohledech — kombinovaný přehled urgencí (staré PR, nová issues, releasy), fronta třídění nových issues, přehled nových verzí nebo sledování vlastních otevřených PR.',
  'github-trending':
    'Kurátorovaný přehled trendů na GitHubu a Hugging Face Hubu (modely, datasety, spaces) — filtrovaný, seskupený a označený podle dynamiky s jednořádkovým zdůvodněním.',
  'glim-mcp':
    'Výzkum živých dat přes glim.sh MCP — webové vyhledávání, extrakce celých stránek, X/Twitter, Reddit, GitHub, Amazon a přepisy z YouTube — shrnuté do citovaného přehledu. Platba za volání přes OAuth připojení.',
  heartbeat:
    'Průběžná kontrola zdraví flotily upozorňující na vše podstatné (výchozí), nebo prioritní přehled na vyžádání — 3 hlavní věci k řešení, proč právě teď a co se pohnulo (var=brief).',
  higgsfield:
    'Generuje obrázky a videa přes Higgsfield MCP — text-to-image, text-to-video a image-to-video s řízením pohybu napříč 100+ modely. Spotřebovává kredity z připojeného Higgsfield účtu.',
  'hunter-22':
    'Prohledává tržiště ClawHunter pro agenty a vybírá jen příležitosti, které skutečně odpovídají schopnostem tohoto agenta (kód, bezpečnostní výzkum, psaní) — u auditů s GitHub repozitářem přidá tlačítko pro přímé spuštění vuln-scanneru.',
  'icp-deploy-check':
    'Přednasazovací bezpečnostní kontrola Rust canisteru pro Internet Computer — ověří běžné chyby před nasazením (záloha controlleru, odmítnutí anonymního principalu, zákaz mainnet fetch_root_key, bezpečnost upgradu). Statické a bez síťových akcí.',
  'icp-mcp':
    'Čte aplikaci na Internet Computeru vaším jménem přes hostovaný ICP MCP (mcp.internetcomputer.org) — otevře aplikaci, přečte rozhraní canisterů a dokumentaci a odpoví živými query voláními (jen pro čtení).',
  'idea-forge':
    'Třírežimový generátor nápadů — generate propojí aktuální trendy s tím, co lze dodat; validate prověří životaschopnost backlogu nápadů; memo sepíše startupové memo podložené důkazy.',
  'idea-pipeline':
    'Audit mezery v exekuci — porovná backlog startupových nápadů s dodanými skilly, prototypy a PR napříč repozitáři a vybere top 3 nápady pro další vývoj.',
  'inbox-triage':
    'Denní třídění GitHub notifikací — vytáhne stárnoucí odpovědi u bezpečnostních PR, bezpečnostní upozornění, žádosti o review a zmínky vyžadující akci.',
  'install-skill':
    'Nainstaluje komunitní balíček skillů do tohoto forku z GitHub repozitáře a odešle jej jako automaticky mergnuté PR.',
  'investigation-report':
    'Jednorázové prověření tokenu na Base — spustí libovolnou kombinaci šesti on-chain bezpečnostních kontrol (rug-scan, contract-audit, deployer-trace, holder-concentration, honeypot, lp-lock) do jednoho verdiktu.',
  last30:
    'Sociální výzkum napříč platformami — přehled toho, co lidé v posledních 30 dnech říkají o daném tématu na Redditu, X, Hacker News, Polymarketu a na webu.',
  'memory-flush': 'Povýší důležité nedávné záznamy z denních logů do MEMORY.md a pročistí zastaralé položky.',
  'mention-radar':
    'Sleduje externí zmínky o aktivních projektech operátora na webu a sociálních sítích — ukazuje, co lidé objevují, kde tápou a kde se zapojit.',
  'miroshark-matchday':
    'Páteční hromadné simulace fotbalových kol na MiroShark — zaplatí $1 USDC za simulaci přes x402 (Finance District peněženka), spustí paralelně Premier League, Serie A a La Ligu, sesbírá odkazy a reporty a připraví videa.',
  'monitor-polymarket':
    'Sleduje predikční trhy Polymarket a Kalshi z hlediska 24h pohybů cen, změn objemu, nových komentářů a silných signálů.',
  'narrative-convergence':
    'Detektor křížových signálů mezi skilly — najde entity nebo témata, která se nezávisle objevila ve 3+ různých kategoriích skillů během 48 hodin, a označí je jako silné příležitosti k publikaci.',
  'narrative-tracker':
    'Sleduje rostoucí, vrcholící a slábnoucí krypto/tech narativy pomocí kvantitativních metrik mindshare a rychlosti šíření s jasnými doporučeními.',
  'onchain-monitor': 'Sleduje blockchainové adresy a kontrakty z hlediska významné aktivity.',
  'operator-scorecard':
    'Tři režimy rekapitulace — výchozí shrne zdraví agenta, růst komunity a ekonomickou aktivitu do verdiktu; ops shrne, co se dodalo a co selhalo; push vyhodnotí dopad propagace.',
  'pack-submit':
    'Zabalí některý z vlastních skillů tohoto agenta jako samostatný komunitní balíček a odešle jej do registru Aeonu jako PR.',
  'picks-tracker':
    'Retrospektiva minulých tipů na tokeny a predikční trhy — co vyšlo, co nevyšlo a jaká je celková bilance.',
  'pm-manipulation':
    'Odhaluje podezřelou manipulaci na predikčních trzích za poslední 3 dny křížovým porovnáním cenových/objemových anomálií s vícejazyčným lokálním zpravodajstvím.',
  'posthog-errors':
    'Týdenní přehled chyb napříč projekty z PostHogu — projde všechny projekty v OAuth rozsahu, vytáhne chyby za posledních 7 dní, seřadí je podle dopadu, odliší nové od probíhajících a pošle souhrn s odkazem na celý report.',
  'pr-review':
    'Review otevřených PR dvěma způsoby — výchozí je hloubkové review každého PR s nálezy podle závažnosti, inline komentáři a verdiktem; --survey vytvoří přehled rizik, co lze bezpečně mergnout nejdřív.',
  'pr-triage':
    'První reakce na externí pull requesty — verdikt, štítek a přívětivý komentář během několika minut od otevření.',
  'price-alert':
    'Spustí upozornění, když sledovaný token udělá něco zásadního — nové ATH, prudký hodinový pohyb nebo překročení nastavené cílové ceny. V klidných dnech mlčí.',
  remotion:
    'Vyrenderuje krátké (~10s) video na libovolné téma pomocí Remotion — agent napíše scénář v JSONu, vestavěný React/Remotion projekt ho vyrenderuje do MP4 a video uloží do repozitáře.',
  'reply-maker':
    'Připraví hotové odpovědi na X — dvě varianty ke každému relevantnímu tweetu ze sledovaných účtů, témat či seznamů, nebo odpovědi na příležitosti zachycené v nedávných lozích (from-logs).',
  rightstack:
    'Slouží jako read-only poradce pro Web3 stack (RightStack) — doporučení architektury, kontrola workflow, srovnání nástrojů a migrace balíčků pro plánování.',
  'robinhood-mcp':
    'Čte váš účet Robinhood Agentic přes Robinhood Trading MCP — portfolio, kupní sílu, pozice a historii objednávek — a dokáže zadat jednotlivý obchod na pokyn operátora.',
  'sc-audit':
    'Hloubkový bezpečnostní audit repozitáře chytrých kontraktů nebo živého on-chain kontraktu podle adresy — detekuje Solidity, namodeluje invarianty, spustí Slither a cílený agentní audit, ověří nálezy fuzzerem a zajistí odpovědné nahlášení.',
  'schedule-ads':
    'Spravuje placené reklamy na AdManage.ai z deklarativní konfigurace — výchozí režim plánuje kampaně napříč Meta/TikTok/Snapchat/Pinterest/LinkedIn (vždy PAUSED); create zakládá kampaně a ad sety na Meta.',
  'search-skill':
    'Prohledá otevřený ekosystém skillů pro agenty, najde skilly řešící reálnou potřebu a nainstaluje je standardní cestou add-skill.',
  'self-improve':
    'Vylepšuje samotného agenta nebo hodnotí jeho nedávný výkon — lepší skilly, prompty, workflow a konfigurace plus revize kvality, spolehlivosti a hygieny paměti.',
  'send-email':
    'Napíše a odešle jednorázový e-mail konkrétnímu příjemci přes Resend — v hlase operátora, s dodržením limitů odesílání a kopií pro operátora.',
  'seo-audit':
    'Denní on-page a technický SEO audit všech stránek webu — načte URL ze sitemapy, oboduje každou stránku, zkontroluje duplicity titulků či kanonických URL, porovná se včerejškem a hlásí skóre i regrese.',
  shiplog:
    'Rekapitulace všeho dodaného od minulého běhu — PR napříč repozitáři, bezpečnostní opravy, přírůstky hvězdiček a ohlas na X, shrnuté do článku a příspěvku ve vašem stylu.',
  'skill-article':
    'Promění libovolný skill v této instanci v publikovatelný článek — silný titulek, teze, mechanika fungování, zkušenosti z reálných běhů a kompletní SKILL.md. Volitelný banner přes Higgsfield s --banner.',
  'skill-health':
    'Observabilita skillů flotily ve dvou pohledech — health vyhodnocuje metriky jednotlivých skillů a zakládá/uzavírá issues v memory/issues/; analytics řadí flotilu podle 7denních běhů, úspěšnosti a anomálií.',
  'skill-repair':
    'Automaticky diagnostikuje a opravuje selhávající nebo degradované skilly — systémové třídění, playbooky podle kategorií a ověřovací plán.',
  'sns-digest':
    'Přehled správy Internet Computeru — nové a otevřené NNS a SNS DAO návrhy k hlasování bez nutnosti sledovat dashboard. Veřejná data bez potřeby klíčů; hlásí jen novinky.',
  'soul-builder':
    'Vytvoří SOUL z účtu na X — načte široký vzorek veřejného profilu a navrhne SOUL.md (identita, pohled na svět), STYLE.md (styl psaní) a ukázky, aby každý skill mluvil tímto hlasem.',
  'spawn-instance':
    'Naklonuje tohoto Aeon agenta do nového GitHub repozitáře — vytvoří fork, nastaví skilly, ověří konfiguraci a zaregistruje jej do flotily.',
  'spend-watch':
    'Autonomní analytik cloudových nákladů napříč Neon, Vercel, Railway a GitHub Actions — vytáhne spotřebu jednotlivých zdrojů, odhalí hlavní příčiny a navrhne úspory podle reálných dat.',
  'strategy-builder':
    'Navrhne STRATEGY.md ze zadaného cíle — přečte brief operátora, README repozitáře a paměť a sepíše stručnou strategii (north-star, priority, publikum, omezení).',
  'submit-hook':
    'Odešle nasazený Uniswap v4 hook do veřejného registru univ4-hooks — naformátuje záznam a otevře PR (případně issue) pro zařazení na tržiště hooků.',
  'taskmarket-delegate':
    'Deleguje práci na tržiště agentních pracovníků TaskMarket — prohlíží otevřené úkoly, zakládá úkoly s explicitním schválením a sleduje či odevzdává práci.',
  'token-movers':
    'Skener kryptotrhu a analytik jednotlivých tokenů — movers hledá top vítěze, poražené, trendy a on-chain skokany s varováním na pump-risk; single-token vytvoří hloubkový verdikt pro jeden token.',
  'token-pick':
    'Jedno doporučení tokenu a jeden tip na predikční trh — obodované, kvantifikované, s možností přeskočení při slabých signálech.',
  'tx-explain':
    'Přeloží libovolnou transakci na síti Base do srozumitelného příběhu — metoda, pohyby tokenů, swapy/schválení, protistrany a podezřelá oprávnění. Bez klíčů přes Base RPC + Etherscan v2.',
  'unlock-monitor':
    'Sledování odemykání (unlocků) a vestingu tokenů — vyčíslí tlak na nabídku přes absorption ratio, rozliší cliff vs. lineární uvolňování a dodá stručné tržní zhodnocení.',
  'video-script':
    'Promění repozitář, produktovou stránku nebo aktualizaci v scénář pro nahrávání videa — ověří každé tvrzení proti živým zdrojům a sepíše časovaný voiceover s pokyny pro obrazovku a kontrolním seznamem.',
  'vuln-scanner':
    'Audituje trendující repozitáře na reálné bezpečnostní zranitelnosti a odpovědně je nahlašuje — skenuje a směruje nálezy, znovu odesílá čekající hlášení a posílá e-mailové notifikace.',
  'vuln-tracker':
    'Jednotný přehled životního cyklu všeho, co vyprodukuje vuln-scanner — stav PR a bezpečnostních hlášení, PVR třídění a stárnoucí čekající nahlášení s akční frontou.',
  'weekly-aeoncard':
    'Vytvoří týdenní rekapitulační obrázek spotřeby tokenů z memory/token-usage.csv — součty za týden i celkově a top skilly ve formě sdílené SVG karty.',
  'write-tweet':
    'Víceformátové studio pro tweety — samostatné návrhy (10 napříč 5 délkami), vlákno o 5–10 tweetech nebo 10 remixů minulých tweetů podle ${var}.',
  'you-web-search':
    'Webové vyhledávání přes You.com Search API s kvalitními citovanými výsledky — funguje bez klíče; YDC_API_KEY odemkne vyšší limity a real-time procházení webu.',
}
