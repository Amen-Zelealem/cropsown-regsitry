#!/usr/bin/env bash
# Draw the record number link with the widget library the staff UI is built with: the versions
# come from the pinned staff-ui (ui/staff-ui/deps.json). No pipeline runs this: run it by hand
# whenever the pinned widget library changes.
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

ref=$(cd "$root" && node -p "require('./ui/staff-ui/deps.json').ref")
upstream="https://raw.githubusercontent.com/OpenG2P/registry-platform/$ref/ui/staff-ui"
mkdir -p "$work/src/i18n"
# The app's own locale-aware Link, and the versions it is built with.
for file in package.json src/i18n/navigation.ts src/i18n/routing.ts; do
  curl -fsSL "$upstream/$file" -o "$work/$file"
done
printf '{"compilerOptions":{"jsx":"react-jsx","paths":{"@/*":["./src/*"]}}}\n' > "$work/tsconfig.json"
mapfile -t packages < <(node -e '
  const { dependencies } = require(process.argv[1]);
  for (const name of ["@openg2p/registry-widgets", "next", "next-intl"]) console.log(`${name}@${dependencies[name]}`);
' "$work/package.json")

# react and react-dom at the newest 19: the widget library asks for a later one than the app names.
npm install --prefix "$work/deps" --no-audit --no-fund --loglevel=error \
  "${packages[@]}" react@^19 react-dom@^19 react-redux@^9 esbuild@0.25.12

NODE_PATH="$work/deps/node_modules" "$work/deps/node_modules/.bin/esbuild" "$root/ci/widgets/record-link.render.mjs" \
  --bundle --platform=node --format=cjs --main-fields=module,main --log-level=warning --tsconfig="$work/tsconfig.json" \
  --define:process.env.NODE_ENV='"production"' --outfile="$work/record-link.cjs"
node --test "$work/record-link.cjs"
