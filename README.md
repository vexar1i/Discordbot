# Discord Bot Dokumentation (Deutsch)

Diese Dokumentation gibt Ihnen eine sachliche und code-nahe Übersicht zum Bot in diesem Projekt:
- Was der Bot macht
- Wie er aufgebaut ist
- Welche Befehle und Systeme am wichtigsten sind
- Welche Code-Muster am häufigsten wiederverwendet wurde
- Welche typischen Stolperfallen im Projekt vorhanden sind

## 1. Was macht der Bot?

Der Bot ist ein kompletter Community- und Staff-Bot für einen Discord-Server (VTC-Kontext) mit diesen Hauptfunktionen:

- Regelwerk posten + Verifizierung per Button
- Bewerbungssystem mit privaten Channels, Approve/Deny, Slot-Anzeige
- Drive-Request-System mit Monats-Kalender, Approval-Flow und Auto-Limits
- Ticket-System mit Channel-Erstellung und Schliessen
- Self-Roles per Buttons
- Moderation (Timeout, Warn, Kick, Ban, Temp-Ban, Purge)
- Utility/Admin (Config-Reload, Bot-Neustart, Embed-Editor, Custom-Message)
- Event-Helfer (Welcome, Picture of the Month, Thumbnail-Reset)

## 2. Projektstruktur

### Dateien im Workspace

- `main.py`: Hauptlogik (Commands, Views, Events, Loops)
- `config.py`: Alle konfigurierbaren IDs, Texte, Rollenlisten, Limits
        (Die ID's müssen auch verändert werden damit der Bot auf adneren Servern funktionirt)
- `.env`: Enthaltenes Secret `DISCORD_BOT_TOKEN`
        (Die .env wird nicht mitgelivert da mit dem token der bot ohne limit gestäuert werden kann)
- `Info`: Zusatz-Referenz zu Discord.py-Grundlagen und Bot-Bausteinen (Deutsch und English)
- `README.md`: Diese Dokumentation

### Grundprinzip der Architektur

- `main.py` importiert alles aus `config.py` mit `from config import *`
- Viele Features bauen auf `discord.ui.View` (Buttons/Dropdowns)
- Slash-Commands laufen über `@client.tree.command`
- Prefix-Commands laufen über `@client.command` (z. B. `!send_message`)
- Beim Start (`on_ready`) werden persistente Views registriert und Loops gestartet

## 3. Start und Setup

## Voraussetzungen

- Python 3.10+ empfohlen
- Discord Bot mit aktivierten Intents (mindestens `members`, `message_content`)
- Bot-Rechte für Rollenverwaltung, Channelverwaltung, Nachrichtenverwaltung

## Installation

1. Installation der Abhängigkeiten:

```bash
pip install -U discord.py python-dotenv
```

2. `.env` neben `main.py` erstellen:

```env
DISCORD_BOT_TOKEN=ihr_bot_token
```
    (Hierfür ist ein erstellen einses Bots notwendig im Discord Dev portal https://discord.com/developers/home)
    (erstellen: Create --> "Build a bot for your server or community" --> Name eingeben --> create)
    (nun auf OAuth2 gehen --> Scropes: bot auswählen --> Bot Permissions: administartor auswählen)
    (dannach: "bot" tap anklicken --> runter scrolen und administartor aktiviren  --> bot token zurücksetzen und koppieren --> in .env einfügen (beispiels token von einem scrap discord bot [MTUwOTE3NzgyMDMxMDQwOTMwNg.G2XmNM.4unPtKcYL4E3X3ABdGhoudgmwUlKUOVIMv71sU]))
    (!!NICHT VERGESSEN den bot vor dem start zu einem server hinzu fügen und die schritt 3 erledigen!!)

3. `config.py` mit Ihren Server-ID/Channel-ID/Roll-ID ersetzen (Guild, Rollen, Channels, Kategorien).
    (Wichtig sonst funktionirt der bot nicht)

4. Bot-Start:

```bash
python main.py
```

## 4. Wichtigste Systeme (Funktion + Aufbau)

## 4.1 Rules + Verify

- Slash: `/setup_rules`
- Slash: `/refresh_rules`
- Button: `Verify`

Ablauf:
- Bot sendet mehrere Regel-Embeds aus `rules_titles` + `rules_descriptions`
- Letztes Embed bekommt `RuleButton` mit Verify-Button
- Klick auf Verify vergibt `veryfied_role_id`

Code-Muster:
- Persistent View via `timeout=None`
- Permissions/Fallback-Checks vor Rollenvergabe

## 4.2 Application-System

- Slash: `/setup_application_slots`
- Slash: `/setup_application`
- Slash: `/close_application`
- Buttons: Approve/Deny
- Dropdown: Rollen-Auswahl für Bewerbungsstart

Ablauf:
- Slot-Embed zeigt aktuelle Team-Auslastung
- Ein Background-Loop aktualisiert Slots alle 5 Minuten
- Bewerber wählt Team im Dropdown
- Bot erstellt privaten Application-Channel
- Staff kann annehmen/ablehnen und Channel schliessen

Code-Muster:
- Channel-Overwrites pro Member + Staff-Rollen
- Slots dynamisch über echte Rollen-Mitglieder (`len(role.members)`)
- Embed-Suche über Titel (`find_message_by_embed_title`)

## 4.3 Drive-Request-System

- Slash: `/setup_drive_request_calender`
- Slash: `/setup_drive_request`
- Slash: `/edit_drive_count`
- Prefix: `!send_request_message`
- Buttons: Approve/Deny/Close(Close erst nach deny oder aprove)
- Dropdown: Monat auswählen

Ablauf:
- Kalender-Embed wird mit Monaten und Limits angelegt
- User wählt Monat -> privater `drive-request-...` Channel
- Staff kann Drive Request approven oder denyen
- Bei Approval:
	- Event-Announcement wird aus Channel-Embed gepostet
	- Monatszähler im Kalender wird hochgezählt
	- Wenn voll: andere offene Requests im Monat werden informiert
- Monatswechsel-Loop sortiert Kalender fortlaufend mit aktuellem Monat vorne

Code-Muster:
- Regex für Monatszeilen im Embed-Text
- Flexible Konfig-Namen mit Fallback (siehe Kapitel 8)
- Auto-Kategorie-Erstellung bei vollen Closed-Kategorien

## 4.4 Ticket-System

- Slash: `/setup_ticket`
- Slash: `/approve_ticket`
- Slash: `/deny_ticket`
- Buttons: `Create Ticket`, `Close Ticket`, `Confirm Close`

Ablauf:
- User erstellt Ticket über Button
- Bot erzeugt privaten Channel mit inkrementierter Nummer
- Staff bearbeitet und schliesst Ticket
- Geschlossene Tickets werden in Closed-Kategorie verschoben

## 4.5 Self-Roles

- Slash: `/setup_selfroles`
- Buttons je Role-Eintrag (Toggle: add/remove)

Ablauf:
- Bot sendet mehrere Self-Role-Embeds
- Pro Bereich werden Buttons dynamisch aus Konfig-Listen gebaut
- Klick toggelt Rolle direkt beim Member

## 4.6 Moderation

Slash-Commands:
- `/timeout_user`
- `/remove_timeout`
- `/warn_user`
- `/remove_warn`
- `/kick_user`
- `/ban_user`
- `/temp_ban_user`
- `/purge_messages`

Highlights:
- Temp-Bans mit max. 2 Wochen
- Wiederanlauf-sicheres Temp-Unban-Setup beim Bot-Start
- Purge mit Filter-Optionen (nur User, Bot-Messages, Ignore-Filter)

## 4.7 Utility/Admin

- `/reload_config`: Lädt `config.py` ohne Neustart neu
- `/restart_bot`: Neustart des Prozesses
- `!send_message`: Flexible Embed-Message mit optionalem Zielkanal/Role-Pings/Thumbnail
- `!edit_embed`: Interaktives Bearbeiten vorhandener Bot-Embeds
- `/reset_thumbnails`: Setzt Thumbnail in Bot-Embeds zentral zurück

## 4.8 Events / Sonstiges

- `on_member_join`: Welcome-Embed + automatische Driver-Rolle
- `on_message`: Fügt in POTM-Channel automatisch 👍/👎 hinzu
- `/get_potm`: Ermittelt monatliche Gewinnerbilder per Reaktionsscore

## 5. Meistgenutzte Commands (Kurzreferenz)

Typische Setup-Commands:

1. `/setup_rules`
2. `/setup_application_slots`
3. `/setup_application`
4. `/setup_drive_request_calender`
5. `/setup_drive_request`
6. `/setup_ticket`
7. `/setup_selfroles`

Häufig verwendete Commands im Betrieb:

- `/refresh_rules`
- `/edit_drive_count`
- `/timeout_user`
- `/warn_user`
- `/purge_messages`
- `/reload_config`
- `!send_message`
- `!edit_embed`

## 6. Die wichtigsten Code-Bausteine (meist genutzte Patterns)

Diese Patterns kommen in diesem Bot regelmässig vor:

## 6.1 Permission Gate

Typisch vor fast jedem Staff-Command:
- Admin ODER Rolle aus einer konfigurierten Liste

Nutzen:
- Einheitliche Zugriffskontrolle

## 6.2 Embed als zentrales UI-Element

Nahezu alle Systemmeldungen laufen über `discord.Embed` mit:
- Titel
- Beschreibung
- Farbe
- Thumbnail

Nutzen:
- Konsistentes Erscheinungsbild
- Klarere Infos für User und Staff

## 6.3 Persistente Views

Buttons/Dropdowns werden als Klassen (`discord.ui.View`) gebaut mit:
- `timeout=None`
- festen `custom_id` Werten
- `client.add_view(...)` in `on_ready`

Nutzen:
- Komponenten funktionieren auch nach Bot-Restart weiter

## 6.4 Konfig-Zentralisierung

Alle IDs, Texte, Limits in `config.py`.

Nutzen:
- Keine "Magic Numbers" in der Feature-Logik
- Änderungen ohne tiefe Codeeingriffe

## 6.5 Regelmässige Refresh-Loops

Asynchrone Tasks aktualisieren:
- Application-Slots (5 Minuten)
- Drive-Request-Kalender (monatlich)

Nutzen:
- Daten bleiben aktuell, ohne manuelle Pflege

## 7. Konfigurationsbereiche

In `config.py` befinden sich unter anderem folgende Bereiche:

- `GUILD_ID`
- alle benötigten Rollen-IDs
- alle benötigten Channel-IDs
- Kategorie-IDs für offene/geschlossene Bereiche
- Limits (z. B. `MAX_DRIVES_PER_MONTH`)
- Textbausteine für Embeds/Nachrichten
- Thumbnail-URLs

Fehlende Reaktionen des Bots stehen häufig mit nicht passenden IDs oder fehlenden Bot-Berechtigungen in Verbindung.

## 8. Wichtige Hinweise und bekannte Stolperfallen

## 8.1 Drive-Calendar Variablennamen

Im Projekt werden teils unterschiedliche Namen verwendet:
- `drive_calender_title` / `drive_calender_description`
- `drive_request_calender_title` / `drive_request_calender_description`

Der Code verwendet an diesen Stellen Fallbacks, damit beide Varianten verarbeitet werden können.

## 8.2 Tippfehler in Namen

Es gibt mehrere historische Schreibweisen wie:
- `calender` statt `calendar`
- `veryfied` statt `verified`

Diese Schreibweisen sind im bestehenden Code enthalten und werden an mehreren Stellen verwendet.

## 8.3 Rechte in Discord

Auch mit korrekter ID scheitern Aktionen, wenn dem Bot Rechte fehlen:
- Rollen vergeben/entziehen
- Channel erstellen/editieren
- Nachrichten löschen
- Mitglieder timeouten/kicken/bannen

## 8.4 Slash-Command Sichtbarkeit

Die Commands sind guild-spezifisch registriert (`guild=GUILD_ID`), deshalb erscheinen sie nur im konfigurierten Server.

## 9. Betrieb und Pflege

Texte, IDs, Limits und Rollenlisten werden zentral über `config.py` gestäuert.

Nach dem Laden der Konfiguration kann der Bot über `/reload_config` aktualisierte Konfigurationswerte ohne kompletten Neustart neu einlesen.

Wenn sich Views, Command-Strukturen oder Startlogik ändern, wirkt sich dies über einen Neustart des Bots auf die Laufzeitregistrierung aus.

Die Funktionsfähigkeit des Bots hängt insbesondere von korrekten Discord-IDs, passenden Rollen-Hierarchien, gültigen Kanalzuordnungen und vorhandenen Berechtigungen ab.
