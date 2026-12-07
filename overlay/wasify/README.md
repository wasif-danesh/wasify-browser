# Wasify Browser code inside Chromium

Everything under `overlay/` in the wasify-browser repo is copied into the Chromium `src/` tree as
it is, before the patches. Wasify's own code lives under `src/wasify/` (this folder), the way
Brave's lives under `src/brave/`. Stage B2 adds `wasify/components/adblock/` here.
