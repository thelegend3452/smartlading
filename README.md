# Smartlading

Smart elbillading for norske husholdninger med **Norgespris**, bygget på Easee Cloud API.

Ladingen skjer kun når nettleien er lav, og ladestrømmen begrenses slik at husholdningen holder seg under et valgt kapasitetstrinn.

## Hvorfor ikke bare bruke Easees innebygde smartlading?

Easees smartlading legger opp ladingen basert på **spotprisen**. Med **Norgespris** koster selve strømmen fast 50 øre/kWh (inkl. mva.), uavhengig av spotprisen – derfor gir ikke spotbasert styring noen besparelse.

Det som derimot varierer, er **nettleien**:

| Kostnadskomponent | Varierer basert på | Håndteres av Smartlading |
|---|---|---|
| Strøm (Norgespris) | Fast pris | — |
| Energiledd (del av nettleien) | Dag vs. natt/helg | ✅ Lader i rimelige perioder |
| Kapasitetsledd (del av nettleien) | Månedlig topplast | ✅ Begrenser strømstyrken for å holde seg under en kW-grense | ## Funksjoner

- Setter lading på pause på hverdager mellom 06:00 og 22:00; lader om natten, i helgene og på helligdager
- Begrenser ladestrømmen slik at `grunnlast + lader` holder seg under `MAX_HOUSE_KW`
- Sikkerhetsmekanisme: Strømbegrensninger utløper automatisk etter 40 minutter, slik at et skript som krasjer aldri kan etterlate bilen låst på 0 A
- Logger energiforbruk til SQLite og genererer månedlige rapporter over kostnader og besparelser
- Manuell overstyring: Mulighet til å tvinge lading med full effekt i et gitt antall timer
- Støtter 1-fase og 3-fase, samt IT-nett (230 V) og TN-nett (400 V)

## Hvordan det fungerer

```mermaid
flowchart LR
    A[Planleggingsløkke<br/>hvert 5. min] --> B{Rimelig tidspunkt?<br/>natt / helg / helligdag}
    B -- Nei --> C[Grense = 0 A]
    B -- Ja --> D[Grense = tilgjengelig kapasitet → ampere<br/>begrenset til MAX_AMPS]
    C --> E[Easee API<br/>set_dynamic_charger_current]
    D --> E
    A --> F[Easee observations API<br/>total energi, effekt, driftsmodus]
    F --> G[(SQLite)]
    G --> H[report.py<br/>månedlige kostnader og besparelser]
    
```

Grenseverdien sendes på nytt kun når den endres, eller hvert 30. minutt, for å holde seg godt innenfor Easees begrensninger for antall API-kall (rate limits).

## Oppsett

```bash
git clone https://github.com/thelegend3452/smartlading.git
cd smartlading
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # legg inn din Easee-innlogging og lader-ID
```

Deaktiver **tidsplan** (schedule) og **smartlading** i Easee-appen, slik at disse ikke kommer i konflikt med skriptet.

## Konfigurasjon (`.env`)

| Variabel | Beskrivelse | Standardverdi |
|---|---|---|
| `EASEE_USER` / `EASEE_PASSWORD` | Samme innlogging som i Easee-appen | — |
| `EASEE_CHARGER_ID` | Laderens serienummer (f.eks. `EH…`) | — |
| `ENERGILEDD_DAG` / `ENERGILEDD_NATT` | Energiledd (nettleie), øre/kWh inkl. avgifter | Elvia-satser for 2026 |
| `NORGESPRIS` | Fast strømpris, øre/kWh inkl. mva. | `50.0` |
| `PAASLAG` | Påslag fra strømleverandør, øre/kWh | `0.0` |
| `MAX_HOUSE_KW` | Maksimal effektbelastning (effekttopp) | `10` |
| `BASE_LOAD_KW` | Estimert forbruk i boligen under lading | `3` |
| `PHASES` / `VOLTAGE` | `1`/`3` og `230` (IT) eller `400` (TN) | `3` / `230` |
| `MAX_AMPS` | Øvre strømgrense (ampere) | `16` |

Tariffene endres hvert år, så sjekk gjeldende prisoversikt hos ditt nettselskap. ## Bruk

```bash
python main.py            # kjør planleggeren
python main.py state      # vis gjeldende status for laderen
python main.py chargers   # list opp ladere på kontoen din
python main.py force 2    # full effekt i 2 timer
python report.py          # rapport for inneværende måned
python report.py 2026 11  # rapport for en spesifikk måned
pytest                    # kjør tester
```

Eksempel på rapport:

```
--- November 2026 ---
Ladet:         212,4 kWh (198,1 billig / 14,3 dyrt)
Kostnad:       187 kr
Besparelse (nettleie vs. dagtid): 30 kr
Maks effekt:   4,9 kW
```

## Prosjektstruktur

```
├── main.py        # løkke for planlegging, CLI-kommandoer
├── easee.py       # Easee API-klient (autentisering, observasjoner, kommandoer)
├── tariff.py      # perioder for nettleie + norske helligdager
├── db.py          # logging til SQLite
├── report.py      # rapport over månedlige kostnader og besparelser
├── config.py      # innlasting av .env-fil
└── tests/         # pytest-tester for tariff-logikk
```

## Merknader

- Easee fjernet det eldre endepunktet `/api/chargers/{id}/state` i 2026 (det returnerer nå 403). Dette prosjektet benytter det nyere **observations API-et** (`/state/{serial}/observations`).
- Uten en leser for HAN-porten (f.eks. Easee Equalizer eller Tibber Pulse), er husholdningens strømforbruk et estimat (`BASE_LOAD_KW`), ikke en faktisk måling.

## Veikart

- [ ] Web-dashbord (FastAPI + React): daglig kWh, kostnader, besparelser og effekttopper
- [ ] Sanntidsmåling av husholdningens forbruk via HAN-leser, for presis styring basert på kapasitetstrinn
- [ ] «Frist-modus»: «bilen skal være klar kl. 07:30»
- [ ] Kjøring på Raspberry Pi ved hjelp av `systemd`
## License

MIT
