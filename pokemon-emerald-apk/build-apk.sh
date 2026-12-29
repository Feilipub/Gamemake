#!/usr/bin/env bash
# Build reproduzível do APK do Emerald Link (netplay Pokémon Emerald).
# Pré-requisitos no ambiente: JDK 17+, Node 18+, Android SDK (platform android-34,
# build-tools 34.0.0, platform-tools) com ANDROID_HOME/ANDROID_SDK_ROOT apontando pra ele.
# Uso: ./build-apk.sh  -> gera android/app/build/outputs/apk/debug/app-debug.apk
set -euo pipefail
cd "$(dirname "$0")"

echo "[1/4] Instalando dependências Node (Capacitor)…"
npm install

echo "[2/4] Sincronizando assets web -> projeto Android…"
npx cap sync android

echo "[3/4] Compilando APK de debug (assinado com a debug key, instalável por sideload)…"
cd android
./gradlew assembleDebug

APK="app/build/outputs/apk/debug/app-debug.apk"
echo "[4/4] Pronto: $(cd .. && pwd)/android/$APK"
ls -la "$APK"
