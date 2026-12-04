# Aeon Dashboard na Synology

Postup je určený pro DS220+ s DSM 7.4.1, procesorem x86-64 a 6 GB RAM. Projekt `aeon-dashboard` poběží odděleně v Container Manageru. Dashboard upravuje konfiguraci Aeonu a odesílá požadavky na spuštění. Výzkum, plánování a výstupy nadále zajišťují GitHub Actions ve vašem forku.

Obraz je ověřený lokálně na Linuxu x86-64. Node.js 24 uvádí pro podporované prostředí x86-64 s glibc jádro Linux 4.18 nebo novější. Na DS220+ s jádrem 4.4.302+ proto při prvním spuštění ověřte, že kontejner přejde do stavu `healthy`. [Podporované platformy Node.js 24](https://github.com/nodejs/node/blob/v24.x/BUILDING.md#platform-list)

## 1. Připravte projekt a přihlašovací údaje

1. Rozbalte zdrojový archiv zvoleného commitu Aeonu do samostatné soukromé složky na NASu, například `/volume1/docker/aeon-dashboard`. Kořen této složky musí obsahovat `Dockerfile` a `docker-compose.yml`. První build stahuje obrazy, balíčky npm a buildové fonty. Na DS220+ může trvat několik minut.
2. Zkopírujte `deploy/synology/synology.env.example` do souboru `.env` v kořeni projektu. Nastavte `AEON_GITHUB_REPO` na svůj fork ve tvaru `vlastník/repozitář` a `AEON_DASHBOARD_HOST` na skutečný DNS název pro HTTPS přístup k dashboardu. Výchozí místní port je 5555. Při kolizi zvolte jiný volný port.
3. Vytvořte `deploy/synology/secrets/` a do souboru `github-token` uložte samostatný GitHub PAT bez uvozovek. Doporučený fine-grained PAT s expirací omezte na jediný Aeon fork. Pro správu dashboardu povolte **Actions, Contents, Pull requests, Secrets a Variables** s přístupem **Read and write** a **Metadata** s výchozím přístupem **Read**. Přidejte **Workflows: Read and write**, pokud Aeon má zapisovat i do `.github/workflows/`.
4. Pro přihlášení do webu zvolte silné samostatné heslo a vytvořte jeho hash na počítači s Dockerem. Příkaz si heslo vyžádá interaktivně.

   ```sh
   docker run --rm -it caddy:2-alpine caddy hash-password
   ```

   Do `deploy/synology/secrets/dashboard-users` uložte jeden řádek ve formátu `aeon <vygenerovaný-hash>`. Složku s oběma soubory v DSM zpřístupněte pouze správcům tohoto projektu. Soubor s tokenem musí být uvnitř kontejneru čitelný pro UID 1000. Obsah tajemství neukládejte do `.env`, obrazu ani Gitu.

Pro instalaci komunitních balíčků zkontrolujte ve forku nastavení **Settings → Actions → General → Allow GitHub Actions to create and approve pull requests** a povolení auto-merge v **Settings → General**, pokud jej repozitář podporuje. Správce to může nastavit jednou bez trvalého administrátorského oprávnění tokenu dashboardu. Pokud využíváte vestavěné propojení **GH_GLOBAL** pro výzkum v Actions, nastavte tento samostatný secret jako dosud s podporovaným klasickým PAT (`repo` a `workflow`). Tlačítko pro převzetí tokenu z `gh` očekává k tomuto konkrétnímu účelu klasické scopes. [Oprávnění fine-grained PAT](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens)

## 2. Spusťte projekt a nastavte HTTPS

1. V **Container Manager → Project → Create** pojmenujte projekt `aeon-dashboard`, vyberte připravenou složku a nahrajte její `docker-compose.yml`. Spusťte projekt. Při samostatných krocích zvolte **Action → Build** a potom **Start**. První start naklonuje větev `main` vašeho forku. Vyčkejte, až bude kontejner dashboardu `healthy`. [Projekty v Container Manageru](https://kb.synology.com/en-global/DSM/help/ContainerManager/docker_project)
2. V **Ovládací panel → Přihlašovací portál → Pokročilé → Reverzní proxy** přidejte samostatné pravidlo. Zdroj nastavte na **HTTPS**, DNS název z `AEON_DASHBOARD_HOST` a port **443**. Cíl nastavte na **HTTP**, `127.0.0.1` a port z `AEON_DASHBOARD_PORT`. Přiřaďte tomuto názvu důvěryhodný certifikát a přístupový profil pro vlastní LAN nebo VPN. Zachovejte původní hlavičku `Host`, v případě potřeby ji v DSM nastavte na tento DNS název. Port kontejneru ponechte na loopbacku a omezte jej v DSM firewallu i pro LAN klienty. [Reverzní proxy a profily přístupu v DSM](https://kb.synology.com/en-in/DSM/help/DSM/AdminCenter/system_login_portal_advanced), [Omezení publikovaných portů Dockeru](https://docs.docker.com/engine/network/port-publishing/)
3. Otevřete `https://<váš-DNS-název>/`, přihlaste se jako `aeon` a zkontrolujte očekávaný fork a poslední běhy v **Runs**. Z okna bez přihlášení musí web vyžádat uživatele a heslo.

Dashboard čte a upravuje pracovní kopii ve svazku `dashboard_state`. **Pull** stáhne nové výsledky a **Push** odešle změny stejně jako při běžném lokálním provozu. Funkce **Found on this machine** hledá v domovské složce kontejneru. Obraz obsahuje Node.js, Git a GitHub CLI. Funkce **Do it for me** vyžaduje CLI konkrétního poskytovatele a kompatibilní OAuth tok. Případné další CLI lze uložit do trvalého `$HOME/.local/bin`. Pro CLI, které očekává prohlížeč nebo lokální callback, proveďte přihlášení na svém počítači a použijte stávající postup v **Connect**, případně nahrajte odpovídající GitHub secret.

## 3. Aktualizujte a zálohujte

1. Pro běžnou aktualizaci nejprve použijte **Pull** v dashboardu. Na upgrade obrazu zastavte pouze projekt `aeon-dashboard` a zazálohujte jeho svazek `dashboard_state` a vlastní nastavení se soubory tajemství. Svazek obsahuje Git checkout včetně rozpracovaných změn a domovský adresář aplikace. Uchovejte také předchozí zdrojový archiv pro návrat.
2. Nahraďte zdrojové složky `apps/dashboard`, `harness-adapter` a `scripts` verzemi z nového archivu. Aktualizujte `Dockerfile`, `.dockerignore`, `docker-compose.yml` a soubory v `deploy/synology`. Ponechte vlastní `.env`, `deploy/synology/secrets/` a existující svazek. Pokud se změnil Compose, uložte nový YAML v **Project → YAML Configurations**.
3. Zvolte **Build** a **Start**. Ověřte přihlášení, stav `healthy` a poslední běhy. Pro návrat opakujte postup s předchozím archivem. Stejný svazek znovu použijte pro tentýž fork. Pro běžnou aktualizaci používejte **Stop**, protože **Clean** a **Delete** mohou odstranit data projektu.

Při rotaci PAT vyměňte soubor `github-token`, znovu vytvořte kontejner dashboardu se stejnou konfigurací a svazkem a ověřte **Runs**. Pak zneplatněte starý PAT. Tyto kroky lze provést z DSM bez diagnostického SSH účtu.

## Ověření obrazu mimo NAS

Na počítači s Dockerem nastavte `.env` z předlohy a z kořene repozitáře spusťte:

```sh
docker compose config -q
docker compose build dashboard
```

Samotné sestavení GitHub token nepotřebuje. Tajemství a přihlášení se používají při spuštění projektu. Odchozí přístup k GitHubu potřebuje až běžící dashboard.
