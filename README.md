# Zinefox

Följ skådespelare, regissörer och andra filmarbetare. Zinefox kollar var fjärde timme om någon du följer har dykt upp i ett nytt projekt. Allt samlas på flödessidan: nya projekt, kommande titlar och nyheter om personerna. Pushnotiser till mobilen finns som tillval.

## Så fungerar det

- Du följer personer med länken till deras IMDb-sida.
- Roboten körs gratis på GitHub Actions. Den slår upp personerna på TMDB (The Movie Database), som har ett öppet API och kopplar varje person till sitt IMDb-id.
- Vill du ha pushnotiser när en ny titel dyker upp kan du slå på det via appen ntfy. Utan den skickas inga notiser alls.
- Nyheter hämtas från Google Nyheter och visas i flödet.
- Flödessidan ligger på GitHub Pages: `https://DITT-ANVÄNDARNAMN.github.io/zinefox/`

Flödessidan har fyra flikar:

- **Nytt:** en utvald titel överst, nya projekt senaste månaden, premiärer som är nära och nyheter grupperade per person.
- **Kommande:** alla filmer och serier som är på gång, sorterade efter premiär.
- **Storfilmer:** de mest efterlängtade filmerna med premiär inom ett år, från TMDB och uppdaterat en gång om dagen. Visas som topplista eller efter premiärdatum, med svenska biopremiärer där de finns. Är någon du följer med märks det.
- **Historik:** allt som har hänt, dag för dag, med filter per person och typ.
- **Följer:** alla du följer, med ett eget sökfält för att lägga till fler.

Sökfältet högst upp är navet. Skriv ett namn eller en titel så kommer förslag från TMDB. Personer har en Följ-knapp till höger, och den som du redan följer är markerad med Följer. Tryck på Följer två gånger för att sluta följa. Söker du på en titel kan du fälla ut den och se regi, manus och de största rollerna, och följa dem direkt.

Tryck på ett namn, i flödet, i sökningen eller under Följer, så öppnas personens sida med porträtt, bakgrund och hela filmografin år för år. Den hämtas direkt från TMDB och fungerar även för personer du inte följer.

Den utvalda titeln överst i Nytt och ettan i Storfilmer visas i Netflix-stil: först scenbilden, sedan tonar en tyst trailer från YouTube in bakom titeln. Ljudknappen uppe till höger slår på ljudet, och Spela trailer öppnar den som en vanlig spelare med kontroller. Trailern pausas när du byter flik, och den startar inte av sig själv om enheten är inställd på reducerad rörelse eller datasparläge. Titlar utan affisch får en typografisk affisch med titel, status och år.

Varje titel visar regi, manus och de största rollerna med sina rollfigurer. Alla namn går att trycka på för personsidan och har en egen liten Följ-knapp (+), som blir en bock när du följer personen. Följer du en skådespelare visas regi och manus först, följer du en regissör visas rollistan först. Titlar som är på gång hämtas om en gång i veckan, så att rollista och handling fylls på när projektet växer.

## Inloggning

Sidan är bara för inbjudna. Den som öppnar adressen utan inbjudan möts av en inloggningssida med en kort beskrivning av vad Zinefox är och rutan *Har du en inbjudan?*. Inga flöden, sökningar eller nycklar syns förrän en giltig inbjudningslänk har klistrats in. *Logga ut på den här enheten* längst ner i inställningarna tar bort nycklarna från enheten.

Observera att repot är publikt. Följlistorna i `profiler/` och flödet i `docs/data/` går därför att läsa direkt på GitHub för den som letar. Nycklarna finns aldrig i repot.

## Familjeprofiler

Zinefox har profiler, ungefär som "Vem tittar?" på Netflix. Varje profil har en egen följlista i mappen `profiler/`, till exempel `profiler/kristian.txt`. Nytt, Kommande, Historik och Följer blir personliga, medan Storfilmer är gemensamt. Roboten hämtar varje person en gång, även om flera profiler följer samma.

**Bjud in någon:** kugghjulet, *Bjud in familjen*, *Kopiera länken* eller *Dela*. Skicka länken privat. Den som öppnar den skriver bara sitt namn för att skapa sin profil och behöver aldrig se några nycklar. Länken innehåller nycklarna, så dela den inte offentligt. Vill du stänga av alla inbjudningar skapar du en ny GitHub-nyckel och tar bort den gamla.

**På hemskärmen:** öppna appen i Safari och välj Dela, *Lägg till på hemskärmen*. På iPhone har appen på hemskärmen eget minne, så inbjudningslänken klistras in en gång i appen (rutan *Har du en inbjudan?*). Byt profil med den runda knappen bredvid kugghjulet.

## Installation

1. **TMDB-nyckel.** Skapa ett konto på themoviedb.org. Gå till Inställningar, API och ansök om en nyckel för utvecklare (icke-kommersiellt bruk). Kopiera *API Key* eller *API Read Access Token*, båda fungerar.
2. **ntfy (valfritt).** Hoppa över det här steget om du inte vill ha notiser. Annars installerar du appen ntfy på mobilen och prenumererar på ett ämne med ett namn som är svårt att gissa, till exempel `zinefox-kristian-7k2p`. Ämnet fungerar som ett lösenord.
3. **Hemligheter i GitHub.** I repot: Settings, Secrets and variables, Actions, New repository secret. Lägg in två hemligheter:
   - `TMDB_KEY` med nyckeln från steg 1
   - `NTFY_TOPIC` med ämnet från steg 2, bara om du vill ha notiser
4. **GitHub Pages.** Settings, Pages. Under Build and deployment väljer du *Deploy from a branch*, sedan grenen `main` och mappen `/docs`. Spara.
5. **Första körningen.** Fliken Actions, välj Zinefox och tryck *Run workflow*. Om GitHub frågar om du vill aktivera workflows, säg ja.
6. **Lägg sidan på hemskärmen.** Öppna flödessidan i Safari, tryck Dela och sedan Lägg till på hemskärmen. Då får den en egen ikon och öppnas som en app.

## Nycklar på flödessidan

Kugghjulet uppe till höger öppnar inställningarna. Nycklarna sparas bara i webbläsaren på enheten, aldrig i repot.

- **TMDB-nyckel:** behövs för att söka. Samma nyckel som i GitHub.
- **GitHub-nyckel:** behövs för att logga in och gör att Följ och Sluta följa sparas direkt med ett tryck. Skapa den på github.com/settings/personal-access-tokens/new, ge den tillgång till bara repot zinefox och sätt Contents till Read and write. Utan den öppnas GitHub med ett färdigt ärende som du skickar, och roboten sköter resten.

## Följa och sluta följa

- **Med sökfältet:** sök, tryck Följ. Tryck Följer två gånger för att sluta följa.
- **Direkt i filen:** redigera din fil i `profiler/`, en rad per person. Det går bra med en IMDb-länk, en TMDB-länk eller `tmdb:123`. Roboten körs automatiskt när filen ändras.

Bara du som äger repot kan lägga till personer via ärenden.

## Inställningar

- **Notiser även för nyheter:** Settings, Secrets and variables, Actions, fliken Variables. Lägg till variabeln `NOTIS_NYHETER` med värdet `ja`. Som standard kommer notiser bara för nya projekt, eftersom stora namn kan förekomma i många artiklar per dag.
- **Hur ofta roboten kör:** raden `cron` i `.github/workflows/zinefox.yml`. `17 */4 * * *` betyder var fjärde timme.

## Bra att veta

- Första gången en person läggs till kommer ingen notis. Personens kommande projekt läggs i flödet direkt i stället.
- Titlar som registreras i efterhand och är äldre än ett år ignoreras, så att du inte får notiser om gamla filmer.
- Pratshower och framträdanden som sig själv filtreras bort.
- TMDB fylls på av användarna. Riktigt tidiga projekt kan ibland synas på IMDb innan de finns på TMDB.
- Repot är publikt, så följlistan och flödet syns för den som letar upp det. Nycklarna ligger som hemligheter och syns inte.
- GitHub pausar schemalagda körningar i publika repon som inte haft någon aktivitet på 60 dagar. Roboten sparar flödet vid varje körning, vilket räknas som aktivitet.

## Filer

| Fil | Vad den gör |
|---|---|
| `zinefox.py` | Roboten |
| `profiler/*.txt` | En följlista per profil, med namnet på första raden |
| `.github/workflows/zinefox.yml` | När och hur roboten körs |
| `docs/index.html` | Flödessidan |
| `docs/data/flode.json` | Flödet som sidan visar, skrivs av roboten |
| `data/tillstand.json` | Robotens minne av vilka titlar och nyheter den redan sett |
| `tester/test_logik.py` | Test mot simulerad data: `python3 tester/test_logik.py` |

## Vill någon annan ha en egen?

Forka repot och följ installationsstegen med egna nycklar. Allt är personligt och körs i var och ens eget GitHub-konto.

Den här produkten använder TMDB:s API men är inte godkänd eller certifierad av TMDB.
