# Zineast

*Appen hette tidigare Zinefox. Repot, adressen, roboten `zinefox.py`, arbetsflödet och de interna nycklarna heter fortfarande zinefox, så att inget som redan används går sönder.*

Följ skådespelare, regissörer och andra filmarbetare. Zineast kollar var fjärde timme om någon du följer har dykt upp i ett nytt projekt. Allt samlas på flödessidan: nya projekt, kommande titlar och nyheter om personerna. Pushnotiser till mobilen finns som tillval.

## Så fungerar det

- Du följer personer med länken till deras IMDb-sida.
- Roboten körs gratis på GitHub Actions. Den slår upp personerna på TMDB (The Movie Database), som har ett öppet API och kopplar varje person till sitt IMDb-id.
- Vill du ha pushnotiser när en ny titel dyker upp kan du slå på det via appen ntfy. Utan den skickas inga notiser alls.
- Nyheter hämtas via Google Nyheter, men bara från seriösa källor: Deadline, Variety, The Hollywood Reporter, IndieWire, Screen Daily, The Guardian, SVT, Dagens Nyheter, Svenska Dagbladet och Svenska Filminstitutet. Allt annat, som skvallersajter och sajter som samlar ihop andras texter, hoppas över.
- Flödessidan ligger på GitHub Pages: `https://DITT-ANVÄNDARNAMN.github.io/zinefox/`

Sidan har fyra flikar:

- **För dig:** allt bygger på dem du följer och har två delar. *Filmer och serier* visar överst upp till tre stora block med trailer: det senaste nya projektet och de närmaste premiärerna. Under dem kommer nya projekt från den senaste månaden och Premiärer framåt, alla kommande filmer och serier per år med filter för film och serie. *I nyheterna* är för den som vill fördjupa sig: varje person du följer med den viktigaste nyheten som stort bildkort och de senaste rubrikerna bredvid, med källans ikon och en liten bild. Tryck på en person, i raden överst eller på Alla rubriker, för att se alla deras nyheter dag för dag.
- **Utforska:** nytt utanför dem du följer, se avsnittet Utforska nedan.
- **Att se:** filmer och serier du vill se vid tillfälle, se avsnittet Att se nedan.
- **Följer:** alla du följer, med ett eget sökfält för att lägga till fler.

Sökfältet högst upp är navet. Skriv ett namn eller en titel så kommer förslag från TMDB. Personer har en Följ-knapp till höger. Den som du redan följer är markerad med Följer. Tryck på Följer två gånger för att sluta följa. Söker du på en titel kan du fälla ut den och se regi, manus och de största rollerna. Du kan följa dem direkt.

Tryck på ett namn, i flödet, i sökningen eller under Följer, så öppnas personens sida med porträtt, bakgrund och hela filmografin år för år. Den hämtas direkt från TMDB och fungerar även för personer du inte följer.

De stora blocken i För dig visas i Netflix-stil: först scenbilden, sedan tonar en tyst trailer från YouTube in bakom titeln. Bara blocket som syns mest spelar. En trailer laddas först när dess block kommer fram på skärmen. Ljudknappen uppe till höger slår på ljudet. Spela trailer öppnar den som en vanlig spelare med kontroller. Trailern pausas när du byter flik. Den startar inte av sig själv i telefoner och surfplattor, eller om enheten är inställd på reducerad rörelse eller datasparläge. Där visas scenbilden, och Spela trailer fungerar som vanligt. Titlar utan affisch får en typografisk affisch med titel, status och år.

I listorna visar varje titel handlingen och knapparna, men inte regi, manus och rollista. Det gör listorna kortare. Allt det finns på titelns egen sida, dit titeln, affischen och *Mer om filmen* leder. Där går alla namn att trycka på för personsidan och har en egen liten Följ-knapp (+), som blir en bock när du följer personen. Titlar som är på gång hämtas om en gång i veckan, så att rollista och handling fylls på när projektet växer.

## Startsidan och inloggning

Zineast är bara öppet för inbjudna. Den som öppnar adressen utan inbjudan ser loggan, en kort beskrivning, frågan *Har du en inbjudningskod?* och en rad om att det är en tidig version. Inga flöden, sökningar eller nycklar syns förrän en giltig kod har skrivits in.

**Bjud in någon:** kugghjulet, *Bjud in*. Skriv namnet och tryck *Skapa inbjudan*. Zineast skapar en personlig kod, till exempel `7K2P9-QXM4H`, som du skickar med sms, kopierar eller delar tillsammans med en länk. Den inbjudna skriver in koden eller trycker på länken och hamnar direkt på sin egen profil. Samma kod fungerar på fler enheter och i hemskärmsappen.

**Aktiva koder** listas under Bjud in. *Ta bort* gör att koden slutar fungera, men den som redan är inloggad förblir det. Vill du stänga ute alla skapar du en ny GitHub-nyckel och tar bort den gamla.

**Din egen telefon:** *Skapa en kod till din egen telefon* ger en kod som loggar in dig som admin.

**Admin och gäster:** bara adminprofilen, den profil som har en adminkod, ser Bjud in, Profiler, Utseende och Nycklar under kugghjulet. Det gäller även på adminens egna enheter: byter admin till en annan profil syns inget av det. Alla andra ser sin profil och Om Zineast.

**Ta bort en profil:** under *Bjud in* listas alla profiler utom adminprofilen. *Ta bort profil*, och ett andra tryck för att bekräfta, tar bort profilens följlista, inbjudningskoder, profilbild, pinkod och Att se. Roboten tar bort profilen ur flödet inom några minuter. Den som redan är inloggad på en enhet loggas inte ut, men kan inte längre komma in med sin gamla kod.

**Redaktören:** i samma lista kan admin välja *Gör till redaktör* på en profil, tänkt för räven Mr. Fox som ska berätta om nyheter i appen. Det finns bara en redaktör och bara admin kan välja den. Redaktören syns inte i profilöversikten, i raden *Andra Zineaster* eller bland mottagarna när någon tipsar, men det den skriver i Zines syns i Utforska. På adminenheten står *Växla till Mr. Fox* i kugghjulet, och inne som räven står *Tillbaka till Kristian*, som frågar efter pinkoden precis som ett vanligt profilbyte. Redaktören behöver ingen egen pinkod. Valet ligger krypterat med familjenyckeln i `familj/redaktor.json` och gäller direkt för alla. *Ta bort som redaktör* gör profilen vanlig igen.

**Så skyddas nycklarna:** koderna sparas krypterade i `familj/inbjudningar.json`. Bara rätt kod låser upp nycklarna (PBKDF2 och AES-GCM). Listan med namn och koder är krypterad med GitHub-nyckeln, som bara inloggade har.

*Logga ut på den här enheten* längst ner i inställningarna tar bort nycklarna från enheten.

## Profil och utseende

- **Namn och bild:** under *Din profil* byter var och en namn och laddar upp en profilbild. Bilderna sparas krypterade i `familj/bilder.json`, så de syns inte publikt.
- **Mörkt:** Zineast finns bara i mörkt utseende, oavsett vad enheten är inställd på.
- **Pinkod:** varje profil måste ha en pinkod på fyra siffror. Den väljs direkt när profilen skapas, och en profil som saknar pinkod, till exempel en från innan det blev ett krav, får välja en så fort den öppnas. Frågan går inte att hoppa över. Pinkoden kan bytas under *Din profil* men inte tas bort. Den behövs när någon byter till profilen, till exempel på en surfplatta som familjen delar. Glömmer någon sin pinkod tar admin bort den under *Låsta profiler*, och personen väljer en ny nästa gång profilen öppnas. Det är ett enkelt lås mellan familjemedlemmar, inget starkt skydd.
- **Nya profiler:** bara admin, alltså adminprofilen på en adminenhet, kan skapa nya profiler med *Ny profil*. Alla andra får sin profil genom sin personliga inbjudningskod, och ser *Har du en inbjudan?* i stället, så att flera i familjen kan dela en enhet. Den som kommer via en äldre inbjudningslänk utan profil kan fortfarande skapa sin egen, en gång, så att redan skickade inbjudningar fungerar som förut. Det är en spärr i appen, inte i GitHub.
- **Utseende (admin):** byt loggan. Den visas på mörk bakgrund, så den ska vara ljus. SVG är bäst. Annars PNG med genomskinlig bakgrund, minst 120 pixlar hög, till exempel 600 × 120, högst 1 MB.
- **Texter (admin):** rubriken och beskrivningen på startsidan, frågan om kod, hjälptexten, märkningen och texten längst ner, hälsningen när någon kommer in och sms:et med inbjudan. Loggan och texterna sparas öppet i `docs/data/sajt.json`, eftersom startsidan behöver dem. Raden om TMDB går inte att ändra.

## Kryptering

Repot är publikt, men följlistorna, flödet och robotens minne sparas krypterade (AES-GCM). Nyckeln härleds ur TMDB-nyckeln, som både roboten (hemligheten `TMDB_KEY`) och appen har. Roboten publicerar ett fingeravtryck av nyckeln i `docs/data/nyckel.json`. Under *Nycklar* visar appen om den har samma nyckel.

- `profiler/<id>.krypt`: en följlista per profil
- `docs/data/flode.krypt`: flödet, packat och krypterat
- `data/tillstand.krypt`: robotens minne
- `familj/`: inbjudningskoder, profilbilder och pinkoder, krypterade med GitHub-nyckeln

Det som syns öppet är koden, loggan och texterna i `docs/data/sajt.json`. Commit-meddelanden och robotens loggar innehåller inga namn. Äldre versioner från innan krypteringen finns kvar i repots historik.

**Byter du TMDB-nyckel:** lägg först den gamla som hemligheten `TMDB_KEY_GAMMAL` och den nya som `TMDB_KEY`. Kör roboten en gång så krypteras allt om med den nya. Sätt sedan in den nya nyckeln i appen.

## Familjeprofiler

Zineast har profiler, ungefär som "Vem tittar?" på Netflix. Varje profil har en egen följlista i mappen `profiler/`, till exempel `profiler/kristian.krypt`. För dig och Följer är personliga. Roboten hämtar varje person en gång, även om flera profiler följer samma.

**På hemskärmen:** öppna Zineast i webbläsaren och välj Dela, *Lägg till på hemskärmen*. På iPhone har appen på hemskärmen eget minne och vet inte att man loggat in i Safari. Därför sparar enheten koden när den används och visar den i adressen som `?kod=…` medan man är på huvudflikarna, och lägger den i appens startadress i manifestet. Genvägen på hemskärmen får då med koden, och appen loggar in direkt första gången den öppnas. Sedan tas koden bort ur adressen i appen. På film- och personsidor står koden inte i adressen, så att den inte följer med om man delar en sida från webbläsaren. Den som har genvägens adress kan logga in, precis som med själva inbjudningslänken, så inbjudan avslutas med en påminnelse om att koden är personlig (texten *Sist i inbjudan* under kugghjulet). Enheter som loggade in innan koden började sparas behöver logga in med koden en gång till för att få med den.

**Dra ned för att uppdatera:** appen på hemskärmen har ingen egen dra ned-funktion, så Zineast har en. Står man högst upp och drar ned med fingret glider en ljus laddningsring fram under toppen och fylls medan man drar. Släpper man när ringen är full väntar appen in det som håller på att sparas, hämtar en färsk kopia och laddar om på samma vy, med nytt innehåll och senaste versionen av appen. Den gör ingenting när sidan är nedscrollad, när en berättelse, en ruta eller en skrivruta är öppen eller när man drar i sidled, och på datorn med mus.

**Ikonen:** de första ikonerna sidan pekar på är PNG (180, 192 och 512 pixlar), så att alla webbläsare, även Firefox, använder räven för genvägen i stället för en bokstav. SVG-ikonen kommer sist, för flikarna i webbläsaren på datorn.

## Installation

1. **TMDB-nyckel.** Skapa ett konto på themoviedb.org. Gå till Inställningar, API och ansök om en nyckel för utvecklare (icke-kommersiellt bruk). Kopiera *API Key* eller *API Read Access Token*, båda fungerar.
2. **ntfy (valfritt).** Hoppa över det här steget om du inte vill ha notiser. Annars installerar du appen ntfy på mobilen och prenumererar på ett ämne med ett namn som är svårt att gissa, till exempel `zinefox-kristian-7k2p`. Ämnet fungerar som ett lösenord.
3. **Hemligheter i GitHub.** I repot: Settings, Secrets and variables, Actions, New repository secret. Lägg in två hemligheter:
   - `TMDB_KEY` med nyckeln från steg 1
   - `NTFY_TOPIC` med ämnet från steg 2, bara om du vill ha notiser
4. **GitHub Pages.** Settings, Pages. Under Build and deployment väljer du *Deploy from a branch*, sedan grenen `main` och mappen `/ (root)`. Spara. Adressen leder vidare till appen i `docs/`.
5. **Första körningen.** Fliken Actions, välj Zinefox och tryck *Run workflow*. Om GitHub frågar om du vill aktivera workflows, säg ja.
6. **Lägg sidan på hemskärmen.** Öppna flödessidan i Safari, tryck Dela och sedan Lägg till på hemskärmen. Då får den en egen ikon och öppnas som en app.

## Nycklar på flödessidan

Kugghjulet uppe till höger öppnar inställningarna. Nycklarna sparas bara i webbläsaren på enheten, aldrig i repot.

- **TMDB-nyckel:** behövs för att söka. Samma nyckel som i GitHub.
- **GitHub-nyckel:** behövs för att logga in, för inbjudningar och för profilbilder. Den gör också att Följ och Sluta följa sparas direkt med ett tryck. Skapa den på github.com/settings/personal-access-tokens/new, ge den tillgång till bara repot zinefox och sätt Contents till Read and write. Utan den öppnas GitHub med ett färdigt ärende som du skickar. Roboten sköter resten.

## Följa och sluta följa

- **Med sökfältet:** sök, tryck Följ. Tryck Följer två gånger för att sluta följa.
- **Följlistan** är krypterad och sköts därför via appen. Roboten körs automatiskt när den ändras.
- **Det tar några minuter.** Roboten startar direkt när någon börjar följa en ny person, men en körning tar ungefär tre minuter. Under tiden står det på För dig att projekten hämtas, med namnet på den man nyss följt. Raden försvinner av sig själv när projekten finns i flödet, som appen kollar var 30:e sekund. Tar det längre än vanligt byter raden text med glimten i ögat: efter sex minuter är servern "lite extra trött", efter tjugo har den "somnat på soffan".
- **Hitta i en lång lista:** från tolv följda visas ett sökfält under Du följer. Det söker både på namn och på titlar, så "Dune" hittar alla som är med i den och raden visar "med i Dune". Filterikonen till höger öppnar Sortera (A–Ö, Senast följda, Mest på gång, Senast aktiv) och Visa bara (de roller som finns i listan, som Skådespelare, Regi, Manus, Musik och Foto, plus Har något på gång). En prick på ikonen visar att något är valt, och en rad som "Regi · Mest på gång · 7 av 41" sammanfattar läget med en Nollställ-länk. Nollställ tömmer också sökningen. Valen sparas per profil i telefonen till nästa gång.

Bara du som äger repot kan lägga till personer via ärenden.

## Inställningar

- **Notiser även för nyheter:** Settings, Secrets and variables, Actions, fliken Variables. Lägg till variabeln `NOTIS_NYHETER` med värdet `ja`. Som standard kommer notiser bara för nya projekt, eftersom stora namn kan förekomma i många artiklar per dag.
- **Hur ofta roboten kör:** raden `cron` i `.github/workflows/zinefox.yml`. `17 */4 * * *` betyder var fjärde timme.

## Bra att veta

- Första gången en person läggs till kommer ingen notis. Personens kommande projekt läggs i flödet direkt i stället.
- Titlar som registreras i efterhand och är äldre än ett år ignoreras, så att du inte får notiser om gamla filmer.
- Pratshower och framträdanden som sig själv filtreras bort.
- TMDB fylls på av användarna. Riktigt tidiga projekt kan ibland synas på IMDb innan de finns på TMDB.
- Repot är publikt, men följlistor, flöde, koder, profilbilder och pinkoder är krypterade.
- GitHub pausar schemalagda körningar i publika repon som inte haft någon aktivitet på 60 dagar. Roboten sparar flödet vid varje körning, vilket räknas som aktivitet.

## Filer

| Fil | Vad den gör |
|---|---|
| `zinefox.py` | Roboten |
| `profiler/*.krypt` | En följlista per profil, krypterad, med namnet på första raden |
| `familj/inbjudningar.json` | Inbjudningskoder, krypterade |
| `familj/bilder.json` | Profilbilder, krypterade |
| `familj/pinkoder.json` | Pinkoder som hashar, krypterade |
| `familj/att-se.json` | Listorna Att se och Sett för varje profil, krypterade |
| `familj/tips.json` | Filmtipsen till varje profil, krypterade |
| `docs/data/nyckel.json` | Fingeravtryck av robotens nyckel |
| `docs/data/sajt.json` | Logga och texter som admin har ändrat |
| `.github/workflows/zinefox.yml` | När och hur roboten körs |
| `docs/index.html` | Flödessidan |
| `docs/data/flode.krypt` | Flödet som sidan visar, skrivs av roboten |
| `data/tillstand.krypt` | Robotens minne av vilka titlar och nyheter den redan sett |
| `tester/test_logik.py` | Test mot simulerad data: `python3 tester/test_logik.py` |

## Vill någon annan ha en egen?

Forka repot och följ installationsstegen med egna nycklar. Allt är personligt och körs i var och ens eget GitHub-konto.

## TMDB:s krav på attribution

Appen har en del som heter *Om Zineast* längst ner i inställningarna. Dit kommer man också via länken i sidfoten. Där, i sidfoten och på startsidan står TMDB:s notis på engelska, exakt som de kräver, med en länk till themoviedb.org. TMDB:s officiella logga (den blå fyrkantiga) hämtas direkt från TMDB:s egen adress, så den är alltid oförändrad. Den visas mindre än Zineast egen logga. Byter TMDB adress på loggan döljs den automatiskt tills adressen uppdateras.

This product uses the TMDB API but is not endorsed or certified by TMDB.

## Att se

Varje titel har ett bokmärke. På affischerna sitter det i hörnet, i de stora blocken och på de breda korten är det en knapp som heter *Lägg till film*, eller *Lägg till serie*. Trycker man hamnar titeln i fliken *Att se*, ett galleri med affischer där det senast sparade ligger först. När du har sett något trycker du *✓ Sett*, så flyttas det till listan *Sett* längre ner. *Ta bort* tar bort en titel ur Att se utan att den räknas som sedd, och titlar i Sett går också att ta bort.

Listan är personlig för varje profil och följer med mellan enheter. Den sparas krypterad i `familj/att-se.json`, med samma nyckel som profilbilderna.

## För dig: dagens urval och Händer just nu

**Blocken överst roterar vid varje besök.** Ett nytt besök börjar när man öppnar appen, drar ned för att ladda om eller kommer tillbaka efter en halvtimme borta. Under besöket står blocken still, så de byts inte när man går tillbaka från en filmsida. Det som är nytt på riktigt kommer först: ett nytt projekt den senaste veckan och en händelse de senaste tre dagarna, till exempel en ny trailer. Därefter kommer en premiär inom två veckor. Övriga platser fylls med *Dagens urval* bland allt som är på gång hos dem man följer. Varje plats väljer bland alla kandidater, och färska titlar, nära premiärer och titlar med trailer har större chans. Den närmaste premiären heter *Nästa premiär* och de andra *Kommande premiär*. Titlarna som låg överst förra besöket hamnar sist i kön, så att man ser något nytt när det finns tillräckligt att välja på. Valet är olika för varje profil.

**Händer just nu** är en rad mellan blocken och Premiärer framåt:
- Premiärer i dag, i morgon och resten av veckan, till exempel *Premiär på fredag*. De räknas fram i appen.
- Händelser från roboten de senaste tre veckorna: *Inspelningen har börjat*, *Inspelningen är klar*, *Ny trailer*, *Har fått premiärdatum* och *Nytt premiärdatum*.

**Det man sparar ger plats åt nytt:** lägger man till en titel i Att se eller markerar den som sedd från ett block överst eller i Händer just nu syns bokmärket fyllt en kort stund. Sedan tonar blocket eller kortet ut och nästa i kön tonar in på samma plats. Trycker man igen inom en dryg sekund ligger det kvar. Titlar man redan har i Att se eller Sett tar inte plats i blocken eller i Händer just nu när flödet ritas. De kommer tillbaka om något nytt händer i projektet efter att man sparade dem, eller när premiären är inom en vecka. Ändras listorna på en annan enhet ritas För dig om när de hämtats.

**Premiärer framåt och Utforska döljer det man redan lagt till:** titlar i Att se eller Sett visas inte i Premiärer framåt eller i raderna i Utforska, så att platsen går till sådant man inte tagit ställning till. Det man sparar medan man står i listan ligger kvar tills man byter flik, så att inget hoppar och man hinner ångra sig. En rad som *7 titlar du redan lagt till är dolda* har knappen *Visa*, som gäller tills appen laddas om eller man byter profil. I Utforska visar varje rad tio titlar. Roboten hämtar upp till tjugo, så att nya fyller på när några döljs, och topp 10 numreras om. Sparade titlar kommer fortfarande tillbaka i Händer just nu när något händer.

**Sugen på …?** (till exempel *Sugen på sci-fi?*) kommer efter Händer just nu, med oväntade tips i den genre profilen är inne på just nu. Den räknas fram i appen, inte av roboten:
- Genren kommer från de senaste titlarna i Sett och Att se. Sedda väger fullt, sparade hälften och ju nyare desto mer. Karusellen roterar mellan de två eller tre starkaste genrerna, en per dag. Drama blir genren bara när inget annat sticker ut, eftersom nästan allt är drama.
- Titlarna kommer från TMDB:s sökning per genre: filmer och serier med bra betyg som inte är de allra mest kända, från en slumpad sida, ungefär var tredje en serie. För skräck, thriller, romantik, historia och musik finns inga seriegenrer, så där blir det bara filmer.
- Det man redan sett, sparat, fått tipsat om eller har i flödet sorteras bort.
- Urvalet gäller hela dagen och sparas i telefonen per profil, så att TMDB bara frågas en gång om dagen och raden står still medan man tittar. Nästa dag kommer ett nytt.
- Lägger man till ett tips i Att se eller markerar det som sett syns bokmärket fyllt en kort stund. Sedan tonar kortet ut och ett nytt tips tonar in på samma plats. Ungefär tio titlar ligger i reserv från dagens hämtning, och när de är slut hämtas en ny sida i samma genre. Ångrar man inom en dryg sekund ligger kortet kvar, och det som en gång visats kommer inte tillbaka samma dag.
- Utan titlar i Sett eller Att se visas ingen karusell.

Roboten jämför varje uppdatering med förra gången. Status och trailer hämtas om var tredje dag för kommande titlar, och premiärdatum vid varje körning. Händelserna sparas på posten i flödet, högst fem per titel. Status och premiärdatum som redan ligger i flödet räknas som senast kända läge, så de händelserna fungerar direkt. Trailern får sin jämförelsepunkt första gången titeln hämtas om, så att inte alla äldre titlar får en *Ny trailer* på en gång.

## Publicering av webbplatsen

Appen publiceras på GitHub Pages av arbetsflödet `.github/workflows/webbplats.yml`, och bara när något i mappen `docs` ändras: appens kod, robotens flöde och sidans texter. Familjens listor, tips, följningar, recensioner, pinkoder och profilbilder sparas i `familj/` och `profiler/` utanför `docs` och bygger därför inte om sidan. Det kräver att Pages källa är *GitHub Actions* under Settings → Pages → Build and deployment. Med den inställningen gäller inte heller GitHubs tak på tio byggen i timmen. Vill man gå tillbaka väljer man *Deploy from a branch* med mappen `/docs` igen.

## Uppdateras av sig själv

Medan appen syns kollar den var 30:e sekund om roboten har skrivit ett nytt flöde, och hämtar det i så fall. Följer du någon dyker personens titlar upp utan att du behöver göra något. Kollen är billig: är inget ändrat svarar GitHub med ett kort besked, som inte räknas mot gränsen för antal anrop. Appen hämtar också det senaste varje gång den kommer tillbaka i bild.

## Utforska

Fliken *Utforska* visar nytt utanför dem du följer, för inspiration eller när du precis har börjat. De här sex raderna är lika för alla profiler:

- **Snart på bio i Sverige:** filmer med svensk biopremiär inom fyra månader, sorterade efter datum. Ett stort block med trailer, sedan en rad att svepa. Blocket byter film varje gång appen öppnas: det väljs bland de åtta närmaste premiärerna med bild, och filmer med trailer får försprång. Valet följer samma besök som blocken i För dig: det byts när man drar ned för att ladda om eller kommer tillbaka efter en halvtimme, och står still däremellan. Raden under står kvar i datumordning, utan filmen i blocket.
- **Högst betyg senaste året:** en topp 10 med stora siffror bakom affischerna. Titlar med högt snitt och många röster, där antalet röster vägs in så att smala titlar med några hundra entusiastiska röster inte hamnar överst. Betyget är publikens på TMDB, inte kritikernas.
- **Mest omtalat just nu:** det som trendar på TMDB den här veckan, filmer och serier. Ett stort block med trailer och sedan ett rutnät.
- **Nytt att streama i Sverige:** filmer som släppts digitalt och serier som haft premiär de senaste två månaderna, på tjänster som ingår i ett abonnemang i Sverige.
- **Svenskt just nu:** svenska filmer och serier från det senaste året och ett halvår framåt.
- **Klassiker att upptäcka:** högt rankade filmer som är minst 25 år gamla. Urvalet roterar från dag till dag.

Direkt under Snart på bio ligger **Årets filmmusik**, med stora kvadratiska albumomslag att svepa mellan så att raden skiljer sig från filmaffischerna. Så väljs albumen:

- Filmerna är de med högst betyg från det senaste året, räknat som i Högst betyg, plus filmer från de senaste två åren som nominerats till eller vunnit Oscar, BAFTA eller Golden Globe för sin musik. En prisad film får ett litet lyft i ordningen och ett märke på omslaget, som *Vann Oscar* eller *BAFTA-nominerad*. Priserna kommer från Wikidata.
- Albumet letas upp i MusicBrainz och måste vara utgivet av filmens egen kompositör enligt TMDB, från rätt år och med filmens namn. Samlingar med poplåtar räknas inte. Det är alltså filmens score, inte en låtlista.
- Omslaget är albumets officiella omslag från Cover Art Archive. Album utan omslag visas inte. Roboten laddar ner varje omslag en gång, i 500 pixlar, och sparar det krypterat i `docs/data/omslag` med ett anonymt filnamn. Appen hämtar det därifrån, vilket går mycket snabbare än via Internet Archives servrar, och börjar redan när appen öppnas. Saknas filen visas omslaget direkt från Cover Art Archive som förut. Omslag som inte längre visas tas bort.
- Korten har ingen beskrivning, så att de blir lika höga i karusellen. Roboten hämtar fortfarande de första meningarna ur albumets artikel på Wikipedia när det finns en, så de kan visas igen om vi vill.
- Varje kort har länkar till Qobuz och Spotify, direkt till albumet när MusicBrainz känner till det, annars en sökning. Filmens namn leder till filmens sida i appen.
- Kompositörens namn öppnar personsidan med alla filmer hen gjort musik till, och plusset bredvid följer hen direkt. På varje film- och seriesida finns dessutom delen *Musik och foto* före Rollista, med kompositören och fotografen och en Följ-knapp som i rollistan. Följda fotografer får rollen Foto i filtret i Följer. En följd kompositör fungerar som en regissör: nya filmer hen skriver musik till dyker upp i flödet, märkta *musik*, och i Följer får kompositörer en egen roll, Musik, i filtret.

Roboten väljer filmerna en gång per dygn och letar upp högst sex album per körning, så att MusicBrainz inte får för många frågor på en gång. Det som hittats sparas, filmer utan album kollas igen efter två veckor och hittade album kollas om ibland så att länkarna fylls på. Raden visar högst tolv album och syns inte alls om inget hittats.

Efter Årets filmmusik ligger **Mer i din smak**, den enda raden som är olika för varje profil. Den räknas fram i appen, inte av roboten, så att listorna stannar hos profilen:

1. Den utgår från de åtta senaste titlarna i Sett och de senaste i Att se, högst tolv sammanlagt. Det man sett väger dubbelt mot det man bara sparat.
2. För varje sådan titel hämtas TMDB:s rekommendationer, alltså vad andra som gillade den också gillade.
3. Förslag som dyker upp för flera av ens titlar hamnar först. Liknande genrer väger lite extra, och det man sett eller sparat senast väger lite mer.
4. Allt man redan sett, sparat eller fått tipsat om sorteras bort, liksom titlar med nästan inga röster.
5. Högst fyra förslag får komma från samma titel, så att raden blir blandad. Raden visar tolv förslag, och varje kort säger varför, till exempel *Eftersom du sett Dune*.

Raden räknas om när man går in i Utforska och något har ändrats, annars högst ett par gånger om dygnet. Den byts aldrig ut medan man tittar på den. Varje titels rekommendationer sparas en vecka på enheten, så att TMDB bara frågas om det som är nytt. Har profilen inget sett eller sparat syns raden inte alls.

Raderna utan stort block går att svepa i sidled. Alla affischer har bokmärket för Att se, och regi och skådespelare i blocken och rutnätet har en följknapp, så Utforska blir en väg in till att följa nya personer. Det finns inga Nytt-märken och inga notiser här. Roboten hämtar raderna en gång per dygn, och var för sig, så att ett fel i en rad inte stoppar de andra.

## Zines

Ett Zine är några rader om en film eller serie, högst 140 tecken. Det kan vara ett omdöme, en förväntan, en tanke om en skådespelare eller vad som helst. Appen sätter ingen etikett på det, eftersom man inte vet vad det handlar om.

- **Innan man sett titeln** har ett Zine inga stjärnor. Har titeln inte haft premiär än står premiären med, till exempel *Premiär 26 november 2027*. Det kan vara en kommande film eller en gammal klassiker i Att se.
- **När man sett titeln** är stjärnorna frivilliga, så ett Zine kan vara bara en tanke eller ett minne. Bara stjärnor utan text stannar hos en själv.
- **Det man skrev innan följer med.** När man markerar något man skrivit om som sett säger meddelandet *Du skrev om den här innan* med knappen *Vad tyckte du?*. I rutan står det man skrev ovanför, och när man sparar ligger det kvar i det nya Zinet som *Du skrev innan* eller, för de andra, *Skrev innan*. Före och efter står bredvid varandra. Tar man bort titeln från Sett blir det man skrev innan Zinet igen.
- **Skriv ett Zine på filmsidan.** Under blocket överst på varje film- och seriesida finns delen *Zines*, med extra luft ovanför. Har man inte skrivit något står en hög bildruta där filmens stillbilder glider långsamt och tonar över i varandra bakom en mörk platta, som i berättelserna. Mitt i står titeln stort, premiären om den är framåt, den vita knappen *Skriv ett Zine* och en kort rad: *Några rader om filmen, före eller efter att du sett den. Ditt Zine syns för de andra i Utforska.* Trycker man öppnas skrivrutan i samma bildruta, med titeln, premiären, stjärnor om man sett titeln, textfältet och *Publicera* eller *Inte nu*. Har man skrivit något står ens Zine där med *Ändra* och *Ta bort Zine*. Under står vad de andra skrivit om titeln. *Har sett* fungerar som förut, för sig själv.
- **Knapparna** för de stora valen, Spela trailer, Mer info, Lägg till film, Har sett, Dela och Skriv ett Zine, har samma textstorlek (15 px) och vikt överallt, och ikonen sitter lika nära texten (8 px) i alla.
- **Bildsidor.** I rutan finns *Lägg till en sida med bild*. Man väljer en egen bild, till exempel biljetten eller kvällen efteråt, och skriver några rader om den om man vill. Upp till tre sidor per Zine, och krysset tar bort en sida. Bilden förminskas i telefonen innan den sparas, så att den långa sidan blir högst 1 280 pixlar och filen hålls liten. I berättelsen blir varje bildsida ett eget steg direkt efter Zinet: bilden står hel mitt på, samma bild ligger suddig bakom, raderna står under och filmen längst ner. På filmsidan står bilderna med raderna under i kortet, i Sett som små bilder under texten.
- **Textfältet** är ett vanligt textfält för telefonens tangentbord, med rättstavning, stor bokstav i början av meningen, emoji och andra språk.
- **Frågan kommer direkt** när man markerar något som sett. Markerar man från Att se fälls *Vad tyckte du om …?* ut inne i listan, under raden. Markerar man direkt på ett kort har meddelandet längst ner knappen *Skriv ett Zine*, som öppnar samma fråga i Sett. Man kan alltid hoppa över med *Inte nu*.
- **Stjärnorna** har ord: Inte för mig, Sådär, Helt okej, Riktigt bra och Mästerverk. Ovanför textfältet står att publiceringar syns på andra profilers Utforska-sida och att bara stjärnor syns bara för en själv.
- **I Sett** står ens Zine under titeln, med *Ändra* och *Ta bort Zine*. Ta bort kräver två tryck. Titlar utan Zine har en liten knapp, *Skriv ett Zine*. Skrev man om titeln innan står det där med *Vad tyckte du?*.
- **I Utforska** är Zinen berättelser, som första rad överst på sidan under rubriken *Zines*. Varje person som skrivit något har en rund profilbild med namnet under. Ringen runt bilden är orange när det finns recensioner man inte sett, med antalet nya i orange under namnet, till exempel *1 nytt Zine* eller *2 nya Zines*. När allt är sett är ringen grå och antalet står kvar, som *3 Zines*. De med något nytt står först. Ens egna Zines står först i raden under rubriken *Du*, med en röd ring i samma röda som rävens halsduk. De räknas aldrig som nya, och i berättelsen finns ingen Dölj-knapp för dem. Betyg utan text stannar i ens egen lista. Det finns ingen tidsgräns: en recension ligger kvar tills man döljer den.
- **Berättelsen** öppnas när man trycker på en profilbild. I telefonen täcker den hela skärmen, på datorn står den som en stående ram i 9:16 mitt på en mörk bakgrund, med pilar på sidorna. Bakom texten glider två eller tre stillbilder från filmen långsamt i sidled och tonar över i varandra. Bilderna är utan text, de mest omtyckta på TMDB först. Finns inga används affischen. Överst står en stapel per recension, profilbilden, namnet och när den skrevs. Nederst står stjärnorna med sitt ord, eller premiären om titeln inte haft premiär än, citatet stort i Fraunces kursiv (storleken följer längden), det personen skrev innan under citatet om det finns något, och under en tunn linje en liten affisch med år, betyget på TMDB, titeln och handlingen i tre rader. Sist kommer *Till filmen* och *Dölj*.
- **Så styr man den:** varje recension visas i sju till fjorton sekunder beroende på längden, en bildsida minst åtta. Sedan går den vidare av sig själv, till nästa person när den förras recensioner är slut. Efter den sista stänger den. Tryck till höger går framåt, till vänster bakåt. Håller man fingret på skärmen står den still. Svep i sidled byter person och svep nedåt stänger. Krysset, Esc och telefonens bakåtknapp stänger också. På datorn fungerar piltangenterna och mellanslag pausar. En person visar sina tio senaste recensioner i tidsordning och börjar på den första man inte sett. En ändrad recension räknas som ny igen. Det man sett sparas per profil på enheten. Handlingen, betyget och bilderna hämtas i samma fråga till TMDB och sparas en månad. Nästa recension förbereds medan man läser. Med minskad rörelse står bilden still. Ett tryck utförs först när telefonens eget klick har kommit fram, så trycket som stänger berättelsen når aldrig sidan under och kan inte råka starta en trailer i Utforska. Sidan bakom låses inte med overflow på body medan berättelsen är öppen. I iPhone gjorde det att menyn längst ner hamnade på fel ställe efter stängningen, så att ett tryck på den nådde filmkortet under och startade trailern, tills man hade scrollat. Berättelsen stoppar i stället själv svep, scrollhjul och piltangenter, och när den stängs står sidan en pixel förskjuten i två bildrutor så att telefonen räknar om var allt ligger. Krysset stänger med fingret när fingret släpper, precis som ett svep nedåt, och klicket efteråt slängs. Med mus och tangentbord stänger klicket som vanligt.
- **Dölj** tar bort recensionen ur Utforska för den egna profilen och berättelsen går vidare. Ångra i rutan som visas tar tillbaka den. Valet sparas per profil på enheten. *Till filmen* öppnar filmens sida i berättelsens ställe, så att bakåt därifrån leder till Utforska.
- **Lagring:** recensionerna ligger krypterade med familjenyckeln i `familj/recensioner.json`, en lista per profil, precis som tipsen. Varje profil skriver bara i sin egen lista. Bildsidornas bilder ligger var för sig, också krypterade med familjenyckeln, i `familj/zinebilder/` med slumpade namn. I Zinet står bara bildernas namn och raderna. Tar man bort en sida eller hela Zinet tas bilden bort ur repot. En bild hämtas först när den ska visas.

## Bilder till nyheterna

Google Nyheters flöde har inga bilder, så roboten letar själv i tre lager:

1. **TMDB:** nämner rubriken en titel som personen är med i, till exempel Dune, används filmens scenbild. Titeln står i ett litet märke på bilden.
2. **Artikelns delningsbild:** roboten följer Googles länk till artikeln och läser bilden som syns när länken delas i en chatt. Den letar efter högst 30 artiklar per körning och provar varje artikel en gång. Länken i appen går sedan direkt till artikeln.
3. **Porträttet:** saknas bild, eller går den inte att ladda, visas personens porträtt.

Källans ikon hämtas från Googles ikontjänst.

## Visste du?

*Visste du? är avstängd tills vidare och ska göras om. Koden finns kvar och slås på igen med `VISA_TRIVIA = true` i `docs/index.html`. Roboten fortsätter att ta reda på vilka titlar som har en artikel.*

Titlar som har en artikel på Wikipedia får knappen *Visste du?* i de stora blocken och på de breda korten. Trycker man fälls en ruta ut med tre eller fyra korta fakta om hur filmen kom till, till exempel utveckling, rollbesättning och inspelning. Fakta hämtas från avsnitten om produktionen, i första hand på svenska Wikipedia och annars på engelska. Inget hämtas förrän man trycker.

Roboten tar reda på vilka titlar som har en artikel, via Wikidata, och kollar titlar utan artikel igen en gång i veckan. Texten från Wikipedia får användas fritt (CC BY-SA), och rutan visar alltid var den kommer från med en länk till artikeln.

## Filmsidan

Sök på en film eller serie, tryck på den och sedan på *Visa filmen*. Sidan har trailern, fakta som längd, premiär i Sverige, genre, betyg, musik och foto, vilka som regisserat och skrivit, hela rollistan med följ-knappar, *Visste du?* och *Lyssna på musiken*. Alla titlar och affischer i appen leder hit, och knappen *Mer om filmen* i blocken och på de breda korten också. Härifrån går *Mer info på IMDb* vidare till IMDb. Adressen är till exempel `#film-693134` eller `#serie-1399`, så att Tillbaka och länkar fungerar som vanligt.

**Överst på film- och seriesidan** står etiketten *Film* eller *Serie* med året bredvid, till exempel *Film · 2024*, ovanför titeln. Skiljer sig originaltiteln står den i mindre text under. Under titeln kommer två rader med tunna ikoner: speltiden efter en klocka och premiären efter en kalender. För filmer är det helst den svenska premiären, till exempel *28 februari 2024 på bio i Sverige*, annars *Premiär* och datumet. För serier står speltiden per avsnitt med antal säsonger och kanal på samma rad, och premiären heter *Första avsnittet*. Sedan kommer brickor: en status när titeln inte är släppt, till exempel *Under inspelning*, genrerna och betyget. Beskrivningen visas i appens läsfont. Fyra rader syns och tonar ut nedåt, och *Läs mer* fäller ut hela texten på plats utan att man lämnar sidan. *Visa mindre* fäller ihop den igen. Är beskrivningen kort syns ingen knapp. Det finns ingen separat faktadel längre, eftersom allt står överst.

**Läsfonten.** Längre texter som beskrivningar och Zines sätts i Schibsted Grotesk, en grotesk ritad för nyhetsläsning som är lätt att läsa i små storlekar på mörk bakgrund. Den ligger i variabeln `--las` i stilmallen, så den byts på ett ställe. Resten av appen använder Manrope, och det orangea citattecknet i Zines är kvar i Fraunces.

**Versionsnummer.** Längst ned i varje vy och under *Om Zineast* i kugghjulsmenyn står appens version, till exempel *Version 13.2*. Den första siffran är antalet dagar som appen har uppdaterats och den andra vilken uppdatering i ordningen det är den dagen, så nästa ändring samma dag blir 13.3 och den första nästa dag 14.1. Bara ändringar i själva appen räknas, inte robotens dagliga data. Numret räknas fram ur historiken i GitHub när sidan publiceras, så det behöver aldrig ändras för hand. Det är till för att man ska kunna se om någon har den senaste versionen.

## Arkivet: Att se, Delat med mig och Sett

Fliken *Arkivet* har tre flöden i en undermeny, som För dig: *Att se* (det man sparat), *Delat med mig* (tips från andra i familjen) och *Sett*. Rubriken Sparat står still när man byter flöde, och antalet till höger gäller flödet man är i. Har man tips man inte sett står antalet i orange på Delat med mig och som "2 nya" vid rubriken. Lägger man till ett tips i Att se stannar man kvar i Delat med mig om det finns fler tips. Var det det sista byter sidan till Att se, där titeln lyser upp. Trycker man ✓ Sett blir knappen turkos och kortet lyfts bort. Sedan glider markören i undermenyn över till Sett, Sett-flödet glider in från höger och titeln man nyss sett lyser upp en stund.

**Sparat är orange, sett är turkos.** En titel man har i Att se syns med rävens orange: bokmärket på affischerna blir en orange rund knapp, och knappen *Sparad* i de stora blocken och på filmsidan fylls i orange. På samma sätt blir en sedd titel turkos. Då ser man direkt vad som gäller utan att läsa. Knapparna bleknar bara när man håller muspekaren över dem på datorn, eftersom en telefon behåller det läget efter ett tryck och knappen annars såg blek ut.

**Sett direkt.** Alla filmer och serier går också att markera som sedda utan omvägen via Att se. På affischerna sitter en liten bock under bokmärket, och i de stora blocken, de breda korten och på filmsidan finns knappen *Har sett* bredvid *Lägg till film*. Bocken och knappen blir turkosa när titeln är sedd. Knappen behåller texten, men ringen med bock blir en fylld bricka så att det syns att man redan tryckt. Man stannar där man är, belöningen kommer som ett meddelande med länken *Till Sett*, och stjärnan uppe i toppen glimrar till. Ett tryck till tar bort titeln från Sett. Var titeln sparad i Att se eller tipsad flyttas den med, tillsammans med vem som tipsade.

**Sök och filtrera i Sett:** när Sett har sex titlar eller fler står samma sorts fält som i Följer överst i listan. Det söker på titel och år medan man skriver, och versaler och accenter spelar ingen roll. Filterikonen till höger öppnar Sortera (Senast sedda, A–Ö, Mitt betyg, Utgivningsår) och Visa bara (Filmer och Serier om listan har båda, Betygsatta, Inte betygsatta, Med recension och Tips från andra när det finns sådana). Inte betygsatta fungerar som en att göra-lista: betygsätter man en titel där försvinner den ur urvalet. En rad som "Inte betygsatta · Mitt betyg · 12 av 80" sammanfattar läget, och Nollställ tömmer både sökningen och valen. Valen sparas per profil på enheten. Markerar man något nytt som sett nollställs sökningen, och den nya raden syns tills man själv söker eller filtrerar.

## Mätaren och nivåer (pausad)

**Mätaren är pausad sedan december 2026.** Den kändes stressande, och den gjorde Zineast till en tävling där man lägger till filmer för poängens skull, gärna gamla, i stället för att följa dem som gör filmerna. Allt som beskrivs nedan är därför dolt: stjärnan och siffran i toppen, mätaren i Sett, nivån under namnen i profilöversikten, pratbubblan, titlarna och nivåtexterna i meddelandena. Recensionerna och betygen finns kvar som förut.

Koden ligger kvar orörd bakom en enda brytare, `const MATARE = false` överst i skriptet i `docs/index.html`. Sätts den till `true` kommer allt tillbaka som det var. Den senaste versionen med mätaren påslagen är commit `df16dab`. Testerna `niva_test` och `profilniva_test` hoppar över sig själva så länge mätaren är pausad.

En tanke för en eventuell ny version är något som utgår från hur man faktiskt tittar, till exempel betygen på filmerna man ser, snarare än hur många titlar man har samlat.

## Betyg

Betygen i appen är publikbetyget från TMDB, med en ljus stjärna framför siffran. Bara betyg med minst 25 röster visas, så att några enstaka röster inte ger ett missvisande betyg. På film- och seriesidan står betyget som en bricka bredvid genrerna.

Fram till december 2026 visades IMDb:s betyg när de fanns, hämtade ur IMDb:s dagliga fil för personligt och icke-kommersiellt bruk. De togs bort för att undvika problem med IMDb:s villkor, eftersom appen delas med inbjudna. Roboten hämtar inte längre filen, och det den sparat för IMDb:s betyg rensas bort. Länkarna till IMDb, som *Mer info på IMDb* och personsidorna, finns kvar. Den glimrande stjärnan finns kvar i koden för den pausade nivåmätaren.

## Profilöversikten

**Profilbilden** under *Din profil* i inställningarna har en liten rund kamera nere till höger, så att det syns att man kan trycka på bilden för att byta den. Har profilen ingen bild än är kameran orange, som en vänlig knuff. Med en bild är den mörk med en tunn ljus kant, så att den syns mot alla bilder.

Översikten har ingen logga, alla vet redan hur den ser ut. Bakom profilerna glider affischer från det den inloggade profilen har sett, som urklipp i ett fanzine utan ramar. De ligger i snedställda spalter bakom en mörk platta, och affischerna från profilens största genrer kommer först, så att bakgrunden antyder smaken. Högst 24 olika affischer används, och bara spalterna rör sig, så att det flyter även i telefonen. Har profilen inte sett något än syns den vanliga mörka bakgrunden. Med minskad rörelse står spalterna still. Längst ned ligger en tydlig Stäng-knapp som alltid syns, när det finns en profil att gå tillbaka till. Profilen man är inne på just nu står stort och luftigt överst, med stort namn och smaktiteln under, så att var och en ser sig själv överst. Byter man profil byter de plats. Innan någon profil är vald står den som enhetens kod hör till där. Under den, efter rubriken *Andra Zineaster*, står alla andra profiler i en rad med mindre bilder och sist *Ny profil* (för admin) eller *Har du en inbjudan?*. I mobilen sveps raden i sidled, på datorn står den centrerad och bryts vid behov. Den stora profilen har den orange ringen.

Enheten minns vilken profil koden hör till när koden används. Äldre enheter som loggade in innan dess visar adminprofilen överst på en adminenhet, och annars den valda profilen. Finns ingen egen profil än, som för den som kommer via en äldre inbjudningslänk, står alla profiler i en rad med vanlig storlek.

## Smaktitel i profilöversikten

I stället för en nivå står en kort titel under namnet i profilöversikten, som beskriver smaken i stället för att räkna. Appen tittar på genrerna i det profilen har sett och det den lagt till i Att se, och kombinerar de två som väger tyngst: sci-fi och drama blir *Rymdpoeten*, western och action *Spaghettisheriffen*, kriminal och thriller *Neonnoir-nörden*, skräck och thriller *Giallo-gourmet*. Ligger tvåan långt efter ettan används ettans egen titel, till exempel *Deckarräven* eller *Dammiga stövlar*. Drama väger lättare, och thriller och komedi lite lättare, eftersom nästan allt är drama.

- Titeln syns bara i profilöversikten, under namnet, i kursiv stil. Under den egna profilen står den större på en rad, under de andra mindre och högst två rader. Titlarna är högst 18 tecken.
- Det man sett väger fullt och det man vill se väger hälften, eftersom det man faktiskt tittat på säger mest om smaken. En titel som finns i båda listorna räknas bara som sedd.
- Den kräver titlar med kända genrer, i Sett och Att se tillsammans. Just nu räcker en enda titel, som ett test (`SMAK_MIN` i `docs/index.html`, var fem innan). Har en profil inga står *Zineasten* under namnet, efter appens eget namn, för dem som var med från början (`SMAK_NY` i `docs/index.html`). Har profilen nog med titlar men genrerna inte hämtats än står ingen titel tills de kommit, så att Zineasten inte blinkar förbi.
- Genrerna hämtas från TMDB en gång per titel, några i taget när profilöversikten öppnas, och sparas på enheten. Titeln ändras långsamt när man ser annat.
- Tv-genrer räknas som sina filmsyskon (Action & Adventure som action, Sci-Fi & Fantasy som sci-fi), och nyheter, reality, talkshow och såpa räknas inte.
- Titlarna finns i `SMAK_EN` (en genre) och `SMAK_PAR` (två genrer) i `docs/index.html` och går lätt att byta eller fylla på.

Så här fungerade den:

Överst i Sett finns mätaren, en turkos stapel som visar hur långt man kommit mot nästa nivå. Nivåerna räknas från listan Sett, så tar man bort titlar sjunker nivån igen.

| Nivå | Sedda titlar totalt | Steg |
|---|---|---|
| 1 | 5 | 5 |
| 2–4 | 15, 25, 35 | 10 per nivå |
| 5–9 | 55, 75, 95, 115, 135 | 20 per nivå |
| 10 | 175 | 40 |
| 11 och uppåt | 225, 275, … | 50 per nivå |

Varje nivå har en egen färg i regnbågens ordning: röd, orange, gul, grön, turkos, blå, indigo, violett, rosa, guld och holografisk från nivå 10. Tidigare nivåer ligger kvar hopträngda längst till vänster, 5 % var och högst halva stapeln, så att mätaren med tiden blir en regnbåge. Färgerna flyter mjukt in i varandra, även där den nuvarande nivån tar vid. Den nuvarande nivåns färg fyller resten. När man når en ny nivå fylls stapeln ända ut, blixtrar, och nivån man just klarat läggs till i regnbågen. Stapeln andas svagt och ett mjukt ljus glider genom hela den fyllda delen då och då. Spåret är mörkare än appens bakgrund.

Efter ✓ Sett byter sidan till Sett, mätaren fylls på och en pratbubbla fälls ner från stapelns undersida, under kometen längst fram. Bubblan säger hur många man sett eller att man nått en ny nivå, med en mening ur `NIVA_TEXT` i `docs/index.html`. Där finns en egen mening för varje film upp till 100, plus 150 och 200. Efter 100 turas meningarna i `NIVA_TEXT_SEN` om, så att varje ny film fortfarande får en kommentar. Mätaren förklarar sig medvetet inte och räknar inte ner till nästa nivå, så att nivåerna blir små överraskningar. Trycker man på stapeln gnistrar den bara till en stund. Bubblan ligger ovanpå innehållet och stängs med krysset eller ett tryck utanför.

Nivån står som en liten ljus stjärna och en siffra med en decimal, ungefär som ett betyg på IMDb. Decimalen visar hur långt man kommit mot nästa nivå och avrundas aldrig uppåt, så 2,9 betyder nästan nivå 3. Stjärnan glimrar till ungefär var fjärde sekund. Siffran står under varje namn i profilöversikten, uppe vid profilknappen och ovanför mätaren. Har man inte sett något än är stjärnan tom och siffran ljusgrå.

Uppe i toppen, bredvid nivån och profilbilden, sitter en liten version av mätaren i samma regnbåge. Den syns inte förrän man sett något och växer fram när man markerar sin första titel. Profilöversikten har ingen liten mätare.

Varje nivå har en titel som står smått bredvid siffran ovanför mätaren, men varken i profilöversikten eller uppe i toppen. Den är bara för en själv: Statisten (nivå 1), Biobesökaren (2), Filmnörden (3), Cineasten (4), Kritikern (5), Manusförfattaren (6) och Regiassistenten (7). Vid 100 sedda blir man Demonregissören, oavsett nivå. Titlarna finns i `NIVA_TITLAR` i `docs/index.html`. En ny titel avslöjas i pratbubblan eller meddelandet när man når den.

## Filmtips

Knappen *Dela* finns i de stora blocken och på filmsidan. Välj vem i familjen som ska få tipset och skriv en hälsning om du vill. Tipset sparas krypterat i `docs/familj/tips.json`. Den som får ett tips ser en prick på Att se och ett meddelande med en länk dit, där listan *Tips till dig* går att fälla ut för att se mer om titeln. Lägger man till en tipsad titel i Att se försvinner tipset ur Tips till dig, men vem som tipsade och hälsningen följer med till Att se och vidare till Sett. *Dela som bild* gör en bild av affischen med titeln, som du kan skicka till vem du vill med telefonens delning. På en dator laddas bilden ner och texten kopieras.

*Dela som bild* gör en bild i storyformat, 9:16 i hög upplösning (1440 × 2560 pixlar), med affischen, titeln, år, film eller serie, betyg, regissör och en kort beskrivning över en suddig bakgrund i titelns egna färger, utan logga eller annan märkning. Allt viktigt ligger inom den del av bilden som Instagram inte täcker med sina knappar. På telefonen öppnas telefonens egen delning, där bilden kan sparas, annars laddas den ner.

## Lyssna på musiken

Filmer och serier som har ett soundtrack får sektionen *Lyssna på musiken* med en knapp till Qobuz och en mindre länk till Spotify, båda med tjänstens egen lilla webbikon. Sektionen ligger på film- och seriesidan, under *Musik och foto* tillsammans med kompositören. I listorna visas ingen musik, så att korten hålls korta. Konstanten `MUSIK_I_LISTOR` i `docs/index.html` slår på knappen *Musik* i korten igen.

**Knapparna i listorna och på filmsidan.** I listorna, alltså För dig, Utforska och personsidorna, är blocken och korten till för att se titlarna. Spara och sett är därför runda ikoner i bildens hörn, ett bokmärke och en bock, precis som på de små korten. I de stora blocken sitter de uppe till höger i bilden, bredvid ljudknappen när en trailer går, och i de breda korten på affischen. Under texten i ett stort block finns bara *Spela trailer* i vitt och *Mer om filmen* som en ram. Dela finns inte i listorna. Film- och seriesidan, dit man går när man vill veta mer, har de stora knapparna *Sparad*, *Har sett* och *Dela*.

Roboten letar efter albumet för titlar som har haft premiär eller har premiär inom en månad, och film- och seriesidan gör samma sak direkt för titlar som roboten inte har kollat. Reglerna är desamma på båda ställena:

- **Bara musik som hör till filmen.** Först frågas Wikidata, där filmer kan vara kopplade till sitt soundtrack. Annars frågas MusicBrainz, en öppen musikdatabas, men därifrån godtas bara album som är märkta som soundtrack. Tidigare kunde vilket album som helst som var kopplat till filmens IMDb-sida komma med, till exempel en artists vanliga album, och det var det som gjorde musiken slumpmässig. Hittas inget visas ingen musik. Hellre ingen musik än fel musik.
- **Rätt album när det finns flera.** Ett album vars namn är filmens namn följt av ord som *Original Motion Picture Soundtrack* går först, och ett där filmens kompositör är artist får ett extra försprång. Album med låtar *inspirerade av* filmen, karaoke och liknande hamnar sist.
- **Länkarna** tas från den utgåva i MusicBrainz som har flest länkar, och albumets namn från samma utgåva. Spotify kan också komma direkt från Wikidata. Saknas Qobuz-länken letar roboten i Qobuz egen sökning efter albumet med rätt artist.
- **Ärliga sökningar.** Finns ingen direktlänk blir länken en sökning, och knappen heter då *Sök på Qobuz* eller *Sök på Spotify*. Sökningen innehåller filmens namn och kompositören, till exempel *Dune: Part Two Hans Zimmer*, vilket träffar bättre än albumets namn.
- **Omprövning.** Reglerna har en version (`MUSIK_VERSION` i roboten). När den höjs prövas alla titlar om efter hand, några i taget, och ett album som inte håller med de nya reglerna tas bort. Titlar utan album kollas igen efter två veckor, och album som bara har sökningar efter en och en halv månad, eftersom länkarna fylls på i MusicBrainz efter hand.

## Betyg

Filmer och serier visar publikbetyget från TMDB, till exempel ★ 7,4, när minst 25 personer har röstat. Det syns på korten, i de stora blocken, på personsidan och i sökningen. Kommande titlar har oftast inget betyg än.
