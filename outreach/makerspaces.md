# Makerspace Outreach — Heilbronn

We are reaching out to two independent Heilbronn project spaces for external support.

- **Experimenta Maker Space** — asking for access to their FDM printers and workspace
- **NxtSpace (Wissensstadt Heilbronn)** — asking for sponsorship of expensive, reusable hardware components

Both requests are independent of the TUM CPS module lab. For what is already available through the TUM course lab, see [`docs/lab_availability.md`](../docs/lab_availability.md).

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

Sehr geehrtes Experimenta-Team,

wir sind ein studentisches Team der Technischen Universität München (TU München) und arbeiten im Rahmen des Kurses „Cyber-Physical Systems & Robotics" (SS 2026) an einem autonomen Drohnen-Projekt namens **AirTUM**.

**Unser Projekt:** Wir bauen ein 3D-gedrucktes Starrflügler-UAV auf Basis des Open-Source-Designs [Flightory Lark](https://flightory.com/product/lark/), das autonom Luftqualitätsmessungen (Feinstaub PM2.5/PM10, CO₂, VOC) in verschiedenen Höhen durchführt. Das Flugzeug wird mit ArduPlane gesteuert und überträgt die Messdaten per MAVLink-Telemetrie an eine Bodenstation.

**Was wir benötigen:** Für den Druck des Rumpfes, der Flügel und der modifizierten Sensornase benötigen wir ca. **800 g LW-PLA** und **100 g PETG** — das Filament bringen wir selbst mit. Die Druckzeit beträgt schätzungsweise 20–30 Stunden auf einem Standard-FDM-Drucker (0,4 mm Düse, 230–240 °C).

Wäre es möglich, die Drucker des Experimenta Maker Space für unser Projekt zu nutzen? Wir würden uns natürlich an alle Regeln und Abläufe des Maker Space halten und den Drucker nach jeder Session sauber hinterlassen.

Gerne stellen wir das Projekt auch persönlich vor oder zeigen unsere CAD-Dateien.

Vielen Dank für Ihre Zeit und wir freuen uns auf Ihre Rückmeldung!

Mit freundlichen Grüßen,
Team 16 — AirTUM
TU München, Cyber-Physical Systems & Robotics, SS 2026

---

## Draft E-Mail — NxtSpace (Wissensstadt Heilbronn)

**To:** info@wissensstadt-heilbronn.de
**Subject:** Projektanfrage: Autonomes Luftqualitäts-UAV (TU München Team) — Hardwareunterstützung

---

Liebes NxtSpace-Team,

wir sind ein studentisches Projektteam der Technischen Universität München und entwickeln im Sommersemester 2026 im Kurs „Cyber-Physical Systems & Robotics" ein autonomes UAV zur Luftqualitätsmessung — **AirTUM**.

**Das Projekt kurz erklärt:**
Wir drucken ein Starrflügler-Flugzeug (Open-Source-Design [Flightory Lark](https://flightory.com/product/lark/)) in 3D, statten es mit einem Sensor-Payload (Feinstaub, CO₂, VOC, NOx, Temperatur, Luftdruck) aus und lassen es autonom Messkampagnen fliegen. Die gesammelten Daten werden geo-referenziert ausgewertet und als interaktive Luftqualitätskarten visualisiert. Das komplette Projekt — Hardware-Design, Firmware und Auswertungs-Skripte — wird als Open Source veröffentlicht.

**Warum wir uns an euch wenden:**
Wir haben gehört, dass der NxtSpace innovative Projekte aktiv unterstützt — auch durch die Bereitstellung von wiederverwendbarer Hardware. Verbrauchsmaterialien (Filament, Kabel, Kleinteile) beschaffen wir selbst. Was für uns als studentisches Team eine echte Hürde darstellt, sind die **langlebigen Kernkomponenten** des Flugzeugs:

| Komponente | Zweck | Kosten |
|---|---|---|
| SpeedyBee F405 Wing (Flugcontroller) | Autonome Steuerung via ArduPlane | ~50 € |
| Matek M10Q-5883 (GPS + Kompass) | Navigation & Positionsbestimmung | ~50 € |
| T-Motor F90 1300KV (Brushless Motor) | Antrieb | ~35 € |
| BLHeli-S 40A ESC (Motorregler) | Motorsteuerung | ~20 € |

Diese Komponenten sind nach dem Projekt vollständig wiederverwendbar und könnten dem NxtSpace oder zukünftigen Projekten zur Verfügung stehen.

**Unsere Anfrage:**
1. Könntet ihr uns die **Kernelektronik** (FC, GPS, Motor, ESC — ca. 155 €) als Leihgabe oder Sachspende bereitstellen?
2. Wäre eine **Projektpartnerschaft** oder eine Präsentation bei euch denkbar?

Wir würden uns sehr freuen, das Projekt persönlich vorzustellen und gemeinsam zu schauen, wie eine Zusammenarbeit aussehen könnte.

Herzliche Grüße,
Team 16 — AirTUM
TU München, Cyber-Physical Systems & Robotics, SS 2026
