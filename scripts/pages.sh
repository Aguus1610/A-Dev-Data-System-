#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p web
ESBUILD=${ESBUILD:-frontend/node_modules/.bin/esbuild}
"$ESBUILD" frontend/pages/main.jsx --bundle --format=iife --tsconfig-raw='{"compilerOptions":{"jsx":"react"}}' --jsx=transform --external:react --external:react-dom/client --banner:js='(function(){function require(id){if(id==="react")return window.React;if(id==="react-dom/client")return window.ReactDOM;throw Error(id)}' --footer:js='})();' --outfile=web/app.js
