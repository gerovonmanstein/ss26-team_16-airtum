# Makerspace Outreach — Heilbronn

We are reaching out to two independent Heilbronn project spaces for external support.

- **Experimenta Maker Space** — asking for access to their FDM printers and workspace
- **NxtSpace (Wissensstadt Heilbronn)** — asking for sponsorship of expensive, reusable hardware components

Both requests are independent of the TUM CPS module lab. For what is already available through the TUM course lab, see the **Source** column in [`docs/hardware_list.md`](../docs/hardware_list.md).

---

## Comparison

| | **Experimenta Maker Space** | **NxtSpace (Wissensstadt)** |
|---|---|---|
| **Operator** | Experimenta gGmbH (science centre) | Wissensstadt Heilbronn / BUGA-Nachfolge |
| **Focus** | STEM education, school projects, public workshops | Startup / innovation ecosystem, project-based work |
| **Target audience** | Schools, families, hobbyists | Students, startups, professionals |
| **3D printing** | Yes (FDM printers available) | Yes (FDM, possibly resin) |
| **Electronics / soldering** | Yes | Yes |
| **Hardware purchasing** | Unlikely (public education focus) | **Yes — for reusable project hardware (not consumables)** |
| **Membership required** | Day pass / workshop booking | Project membership / application |
| **Best fit for AirTUM** | 3D printing the airframe (LW-PLA / PETG) | Sponsoring reusable hardware: FC, GPS, ESC, motor |
| **Website** | [experimenta.de](https://www.experimenta.de) | [wissensstadt-heilbronn.de](https://www.wissensstadt-heilbronn.de) |

### Recommendation

- **Experimenta**: Ask for access to their FDM printers for the LW-PLA airframe and PETG nose bay parts.
- **NxtSpace**: Ask for sponsorship of **reusable hardware** only — flight controller (~50 €), GPS (~50 €), motor (~35 €), ESC (~20 €). These are durable components that could remain with the lab after the project. Do **not** ask for consumables (filament, sensors, cables).

---

## Draft E-Mail — Experimenta Maker Space

**To:** makerspace@experimenta.de
**Subject:** Unterstützung für studentisches UAV-Projekt (TU München) — 3D-Druck

---

Sehr geehrtes Experimenta MakerSpace-Team,

wir sind ein studentisches Team für ein Modul am TUM Campus Heilbronn und arbeiten im Rahmen des Kurses „Cyber-Physical Systems & Robotics" (SS 2026) an einem autonomen Drohnen-Projekt namens **AirTUM**.

**Unser Projekt:** Wir bauen ein 3D-gedrucktes Starrflügler-UAV auf Basis des Open-Source-Designs Flightory Lark, das autonom Luftqualitätsmessungen (Feinstaub PM2.5/PM10, CO₂, VOC) in verschiedenen Höhen durchführt. Das Flugzeug wird mit ArduPlane gesteuert und überträgt die Messdaten per MAVLink-Telemetrie an eine Bodenstation.

Für den Druck des Rumpfes, der Flügel und der modifizierten Sensornase benötigen wir ca. **800 g LW-PLA** und **100 g PETG** (das Filament bringen wir selbst mit). Die größten Einzelteile (Rumpfsegmente, Flügelabschnitte) haben Abmessungen von bis zu ca. **220 × 100 × 80 mm**, weshalb wir einen Drucker mit einem **Bauraum von mindestens 220 × 220 × 200 mm** benötigen. Gedruckt wird mit einer **0,4 mm Düse** bei **230–240 °C** (LW-PLA) bzw. **220–230 °C** (PETG). Die Gesamtdruckzeit schätzen wir auf **20–30 Stunden**, aufgeteilt auf mehrere Sessions.

Gerne stellen wir das Projekt auch persönlich vor oder zeigen unsere CAD-Dateien.

Vielen Dank für Ihre Zeit und wir freuen uns auf Ihre Rückmeldung!

Mit freundlichen Grüßen,
Gero von Manstein

Team 16 — AirTUM
TUM Campus Heilbronn, Cyber-Physical Systems & Robotics, SS 2026

---

## Draft E-Mail — NxtSpace (Wissensstadt Heilbronn)

**To:** info@wissensstadt-heilbronn.de
**Subject:** Projektanfrage: Autonomes Luftqualitäts-UAV (TU München Team) — Hardwareunterstützung

---

Liebes NxtSpace-Team,

wir sind ein studentisches Team für ein Modul am TUM Campus Heilbronn und arbeiten im Rahmen des Kurses „Cyber-Physical Systems & Robotics" (SS 2026) an einem autonomen Drohnen-Projekt namens **AirTUM**.

**Unser Projekt:** Wir drucken ein Starrflügler-Flugzeug (Flightory Lark) in 3D, statten es mit einem Sensor-Payload (Feinstaub, CO₂, VOC, NOx, Temperatur, Luftdruck) aus und lassen es autonom Messkampagnen fliegen. Die gesammelten Daten werden geo-referenziert ausgewertet und als interaktive Luftqualitätskarten visualisiert. Das komplette Projekt, Hardware-Design, Firmware und Auswertungs-Skripte wird als Open Source veröffentlicht.

**Warum wir uns an euch wenden:**
Wir suchen einen Ort, an dem wir regelmäßig arbeiten, drucken und löten können und haben gehört, dass der NxtSpace genau das für innovative Projekte bietet. Konkret würden wir uns über Folgendes freuen:

- **Zugang zu einem FDM-3D-Drucker** — Bauraum mind. **220 × 220 × 200 mm**, 0,4 mm Düse, 230–240 °C fähig (LW-PLA / PETG). Druckzeit ca. 20–30 h, aufgeteilt auf mehrere Sessions. Filament bringen wir selbst mit.
- **Zugang zu einer Lötstation** — Temperaturgeregelt, für Arbeiten an Steckverbindern (JST-SH 1,0 mm, XT60), Durchsteck- und SMD-Bauteilen (0805). Flussmittel und Lötzinn bringen wir selbst mit.
- **Grundwerkzeug** — Digitalmultimeter, Seitenschneider, Abisolierzange, Pinzette, Schraubenzieher-Set (PH0/PH1, Schlitz), Heißluftpistole (für Schrumpfschlauch)
- **Einen Arbeitsplatz** für Aufbau, Verkabelung, Tests und Debugging (ESD-Matte wäre ideal, aber kein Muss)

Diese Ressourcen wären für uns als studentisches Team eine große Unterstützung und sind natürlich Infrastruktur, die ihr für viele weitere Projekte nutzen könnt.

Wir würden uns sehr freuen, das Projekt persönlich vorzustellen und gemeinsam zu schauen, wie eine Zusammenarbeit aussehen könnte. Gerne zeigen wir auch unsere CAD-Dateien und den aktuellen Projektstand.

Herzliche Grüße,
Gero von Manstein

Team 16 — AirTUM
TUM Campus Heilbronn, Cyber-Physical Systems & Robotics, SS 2026
