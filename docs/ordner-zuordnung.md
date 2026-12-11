# Lokale Ordner – Zuordnung zu den Themen (Stand 02.12.2026)

Basisordner auf dem Rechner **int4006** (Windows, Benutzer jukr), liegt in OneDrive:

`C:\Users\jukr\OneDrive - kreyenberg.eu\Desktop\Claude`

| Thema | Unterordner | Inhalt / Zweck |
|---|---|---|
| **FINDUS** – Werkzeugverwaltung (Zoller, Werkzeuglisten, Rüstblätter) | `...\Claude\Findus` | Eingangsdaten für FINDUS-Threads |
| **LUNA** – Ursprung, Nachweise, Ausfuhr (Proforma, DEXPDF, LLE) | `...\Claude\Luna` | Eingangsdaten für LUNA-Threads |

## Regeln für jeden Thread
1. Die Freigabe eines Ordners gilt immer **nur für die jeweilige Unterhaltung**. Sie hängt nicht dauerhaft am Projekt. Deshalb fordert Claude zu Beginn eines Threads den Zugriff neu an (`device_request_folder_access`). Der Nutzer bestätigt das in der Desktop-App.
2. Es wird **nur der passende Unterordner** angefordert: in einem FINDUS-Thread nur `Findus`, in einem LUNA-Thread nur `Luna`. Den Basisordner gibt es nur, wenn ein Thread beide Themen braucht.
3. **Standard ist nur Lesen.** Geschrieben wird nur auf ausdrücklichen Wunsch, dann in einen Unterordner `Ausgabe`. Gelöscht wird nie. Technisch ist „nur Lesen“ dabei nicht erzwungen, es ist eine Absprache.
4. Der Ordner liegt in OneDrive. Änderungen werden synchronisiert. Dateien, die nur in der Cloud liegen, werden beim Lesen heruntergeladen. Ältere Stände lassen sich über den OneDrive-Versionsverlauf wiederherstellen.
5. Der Rechner muss an sein und die Claude-Desktop-App muss laufen, sonst ist kein Zugriff möglich (auch nicht für geplante Aufgaben).
