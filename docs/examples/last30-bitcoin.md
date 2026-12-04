# Last 30 Days – Bitcoin

*4. 11.–4. 12. 2026 · 7 použitých položek z 5 platforem · bez X.*

**Offline ukázka na syntetických podkladech.** Odkazy identifikují testovací položky. Čísla, účty a názory ilustrují strukturu reportu.

## Verdikt

Domácí uživatel na Redditu obhajuje úsporný uzel, zatímco komentář HN požaduje zvlášť měřit archivaci po synchronizaci. V dostupných příspěvcích jde o rozdílné cíle provozu, které nelze posoudit jedním měřením. [Reddit](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testa/) · [Hacker News](https://news.ycombinator.com/item?id=999001)

## Co se změnilo

Předchozí okno 5. 10.–4. 11. zachytilo debatu o nákladech na uzel a o měření po synchronizaci. V novém okně se objevil výslovný argument o dostupnosti starých bloků. Srovnatelná odezva pro doložení zesílení nebo obratu postoje chybí. [Archivace, 1. 12.](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testb/)

## Pět hlavních zjištění

1. Domácí ověřování a zpřístupňování archivu mají jiné požadavky. [Reddit](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testa/)
2. Archivní uzly mají podle menšinového názoru hodnotu pro dostupnost starších bloků. [Reddit](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testb/)
3. První synchronizace a běžný provoz mají odlišné nároky na disk. [Hacker News](https://news.ycombinator.com/item?id=999002)
4. Popis benchmarku uvádí dvě konfigurace a jeden disk. Používání nástroje z něj nelze určit. [GitHub](https://github.com/example-fixture/bitcoin-node-benchmark)
5. Testovací abstrakt hodnotí latenci ve 12 scénářích. Souhrn sám nestačí k určení dopadu na konkrétní uzel. [arXiv](https://arxiv.org/abs/9999.00001)

## Narativy

### Úspora na domácím uzlu a dostupnost archivu mají odlišné cíle

HN 7. listopadu nastolilo cenu archivace a upozornilo na potřebu měřit po synchronizaci. Reddit 12. listopadu popsal podmínku, za níž je pro domácí uzel přijatelný režim s omezenou historií. Oba komentáře reagují na tentýž článek. Dokládají různé reakce, zatímco článek je jeden původní zdroj. Samostatný komentář na HN z 20. listopadu doporučuje oddělit prvotní synchronizaci od ustáleného provozu. Prosincová námitka Redditu přidává hledisko dostupnosti starých bloků. Pro ověření praktického dopadu by bylo potřeba znát podmínky benchmarku a samostatná měření obou režimů. [HN z 7. 11.](https://news.ycombinator.com/item?id=999001) · [HN z 20. 11.](https://news.ycombinator.com/item?id=999002) · [Benchmark](https://github.com/example-fixture/bitcoin-node-benchmark)

> „Pruned režim je přijatelný, pokud domácí uzel nemusí poskytovat celý archiv.“ [test-reddit, 12. 11.](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testa/)

> „Menšinový argument požaduje archivní uzly kvůli dostupnosti starých bloků.“ [test-archive, 1. 12.](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testb/)

## Menšinový pohled

Testovací autor test-archive hodnotí dostupnost historických bloků pro síť. Z jeho komentáře neplyne, že by každý uživatel měl provozovat plný archiv. [Komentář](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testb/)

## Mapa sentimentu

| Narativ | Reddit | Hacker News | X |
|---|---|---|---|
| Archivace a domácí ověřování | Smíšený postoj. Úspora pro domácnost a požadavek na dostupnost archivu. | Podmíněný postoj. Výsledky závisí na fázi provozu. | Bez podkladů. |

## Datové body

- **Dvě konfigurace na jednom disku**, popis benchmarku, 18. 11. [GitHub](https://github.com/example-fixture/bitcoin-node-benchmark)
- **12 scénářů latence**, testovací abstrakt, 25. 11. [arXiv](https://arxiv.org/abs/9999.00001)

## Samostatné signály

Citlivost latence na špičky je výzkumný signál z jediného abstraktu. Ve vzorku chybí nezávislá replikace. [arXiv](https://arxiv.org/abs/9999.00001)

## Výrazné hlasy

- **test-reddit** konkretizoval podmínku, za níž považuje pruned režim za přijatelný. [Reddit](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testa/)
- **test-storage** rozlišil synchronizaci a běžné nároky na disk. [Hacker News](https://news.ycombinator.com/item?id=999002)

## Predikční trhy

Testovací cena Ano v jedné cenové otázce činila **55 % k 2. 12.** Další časový bod chybí. Trh neposkytuje měření nákladů uzlů. [Polymarket](https://polymarket.com/event/bitcoin-fixture)

## Otevřené otázky

- Jak se mění spotřeba disku po synchronizaci? Porovnat opakovaná měření obou konfigurací při stejné zátěži.
- Kolik archivních uzlů je potřeba pro dostupnost starých bloků? Získat nezávislé měření dostupnosti a rozložení uzlů.
- Opakuje se vztah mezi špičkami a latencí mimo testovací scénáře? Zopakovat měření na odlišném vzorku.

## Fakta, interpretace a spekulace

**Fakta o podkladech.** Popis benchmarku uvádí dvě konfigurace. Komentář HN rozlišuje fáze provozu. **Interpretace.** Rozdíl mezi postoji částečně vychází z odlišného účelu uzlu. **Spekulace.** Vzorek nedokládá, že by širší používání úsporných uzlů již ovlivnilo dostupnost historie. [GitHub](https://github.com/example-fixture/bitcoin-node-benchmark) · [Hacker News](https://news.ycombinator.com/item?id=999002)

## Praktická relevance

Vývojář může zopakovat benchmark se dvěma oddělenými měřeními. Pro kryptoměnový výzkum zůstává otevřená otázka dostupnosti historických bloků. Cenový testovací kontrakt investiční závěr nepodporuje.

## Zdroje a spotřeba API

- Reddit: [domácí uzel](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testa/), [archivace](https://www.reddit.com/r/Bitcoin/comments/zztest/_/testb/).
- Hacker News: [archivace](https://news.ycombinator.com/item?id=999001), [měření disku](https://news.ycombinator.com/item?id=999002).
- GitHub: [benchmark](https://github.com/example-fixture/bitcoin-node-benchmark).
- arXiv: [abstrakt](https://arxiv.org/abs/9999.00001).
- Polymarket: [cenová otázka](https://polymarket.com/event/bitcoin-fixture).

Yahoo Finance poskytlo v testovacím vstupu pouze titulek. X, YouTube, StockTwits a WebSearch se při offline ověření nevolaly. X: 0 pokusů, 0 stránek, 0 stažených položek, cache nepoužita, rezervace a odhad **0 USD**.
