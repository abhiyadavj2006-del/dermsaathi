# DermSaathi — Hindi-first skin-health companion for rural India

**Live demo:** https://dermsaathi-abhi-f4ad.vercel.app

DermSaathi helps a person take the first step when a skin problem starts: take a photo
(optional), answer five simple questions in Hindi, and get clear guidance — a red, amber
or green urgency colour, plus where to go next.

- **Photo (optional):** the photo stays on your phone. It is never uploaded, stored or sent anywhere.
- **5 questions in Hindi:** about symptoms, pain, fever, spread and duration.
- **Urgency colour:** red — go today; amber — visit soon; green — watch at home.
- **Nearest clinic guidance** when a visit is needed.

## Honest by design

- Rule-based triage only. DermSaathi does **not diagnose** and is not a substitute for a doctor.
- Guidance only — a doctor decides treatment.
- The demo uses sample data. No diagnostic accuracy is claimed.

## Tech

A single static HTML file (`index.html`) — no backend, no tracking, no uploads. Works
offline once loaded; the triage runs on-device.

## Context

Built by Abhi Yadav (GOEL Institute of Technology and Management, Lucknow) for
Health Hackathon 3.0 (VIT Bhopal × Johns Hopkins). The presentation deck is in this repo:
`dermsaathi-health-hackathon-v2.pptx`.
