# Convenience targets for the tokymaker-mcp package.
#
# Phase 6k: build a Developer ID-signed .app with proper entitlements so
# macOS shows "Tokymaker MCP wants to use Bluetooth" on first launch.

.PHONY: app clean test sign sign-unlocked notarize notary-creds wheel dmg

# Build dir for py2app — kept separate from the main package root because
# setuptools 80+ + py2app + pyproject.toml's [project.dependencies] don't
# compose (py2app rejects install_requires). app-build/ contains a copy of
# setup-app.py so py2app sees no pyproject.toml in its cwd.
APP_BUILD := app-build

SIGNING_ID := Developer ID Application: Toky Labs Limited (Q2VT5KF55Z)
APP := dist/tokymaker-mcp.app

app: build sign
	@echo ""
	@echo "Bundle built at: $(PWD)/$(APP)"
	@du -sh $(APP) | awk '{print "Size:", $$1}'

build:
	mkdir -p $(APP_BUILD)
	cp setup-app.py $(APP_BUILD)/setup.py
	rm -rf $(APP_BUILD)/build $(APP_BUILD)/dist
	. .venv/bin/activate && cd $(APP_BUILD) && python setup.py py2app
	rm -rf $(APP)
	mkdir -p dist
	cp -R $(APP_BUILD)/dist/tokymaker-mcp.app dist/

# Inside-out hardened-runtime signing. py2app puts a launcher at
# Contents/MacOS/<exe> and an inner python at Contents/MacOS/python; both
# need entitlements. .dylib / .so files only need the hardened runtime —
# no entitlements, otherwise codesign chokes on resources-without-info.
sign:
	@echo "==> Signing dylibs and .so extensions"
	@find $(APP) -type f \( -name "*.dylib" -o -name "*.so" \) -print0 | \
		xargs -0 -I{} codesign --force --timestamp --options runtime \
			--sign "$(SIGNING_ID)" "{}"
	@echo "==> Signing frameworks (if any)"
	@if [ -d "$(APP)/Contents/Frameworks" ]; then \
		find "$(APP)/Contents/Frameworks" -maxdepth 3 -name "*.framework" -type d | while read f; do \
			codesign --force --timestamp --options runtime --sign "$(SIGNING_ID)" "$$f" || exit 1; \
		done; \
	fi
	@echo "==> Signing inner python interpreter"
	codesign --force --timestamp --options runtime \
		--entitlements entitlements.plist \
		--sign "$(SIGNING_ID)" \
		"$(APP)/Contents/MacOS/python"
	@echo "==> Signing launcher"
	codesign --force --timestamp --options runtime \
		--entitlements entitlements.plist \
		--sign "$(SIGNING_ID)" \
		"$(APP)/Contents/MacOS/tokymaker-mcp"
	@echo "==> Signing outer bundle"
	codesign --force --timestamp --options runtime \
		--entitlements entitlements.plist \
		--sign "$(SIGNING_ID)" \
		"$(APP)"
	@echo "==> Verify"
	codesign --verify --deep --strict --verbose=2 "$(APP)"
	codesign -dv --verbose=2 "$(APP)" 2>&1 | grep -E "Identifier|Authority|TeamIdentifier|Sealed|Entitlements" || true
	@echo "==> Gatekeeper assess (signed-but-not-notarized -> expect 'rejected'; OK for self-use)"
	spctl --assess --type execute --verbose "$(APP)" || true

# Fallback: if the login keychain is locked and codesign returns
# errSecInternalComponent, run `make sign-unlocked KEYCHAIN_PASSWORD=...`.
sign-unlocked:
	@if [ -z "$$KEYCHAIN_PASSWORD" ]; then echo "Set KEYCHAIN_PASSWORD env var"; exit 2; fi
	security unlock-keychain -p "$$KEYCHAIN_PASSWORD" login.keychain-db
	$(MAKE) sign

# --- Notarization (Phase 0) -------------------------------------------------
# Removes the "Apple cannot check it for malicious software" Gatekeeper warning
# that downloaded (non-locally-built) .apps show. Signing proves WHO made it;
# notarization proves Apple SCANNED it. Both are needed for a clean download.
#
# ONE-TIME SETUP (you do this — needs your Apple ID):
#   1. Create an app-specific password: appleid.apple.com -> Sign-In & Security
#      -> App-Specific Passwords.
#   2. Store it once so the Makefile never sees the password:
#        make notary-creds APPLE_ID=you@example.com APP_PASSWORD=xxxx-xxxx-xxxx-xxxx
#   3. Then: make notarize   (after `make app`)
NOTARY_PROFILE := tokylabs-notary
TEAM_ID := Q2VT5KF55Z

notary-creds:
	@if [ -z "$$APPLE_ID" ] || [ -z "$$APP_PASSWORD" ]; then \
		echo "Usage: make notary-creds APPLE_ID=you@example.com APP_PASSWORD=xxxx-xxxx-xxxx-xxxx"; exit 2; fi
	xcrun notarytool store-credentials "$(NOTARY_PROFILE)" \
		--apple-id "$$APPLE_ID" --team-id "$(TEAM_ID)" --password "$$APP_PASSWORD"
	@echo "Stored notary credentials under profile '$(NOTARY_PROFILE)'. Now: make notarize"

notarize:
	@test -d "$(APP)" || { echo "No signed app at $(APP) — run 'make app' first."; exit 2; }
	@echo "==> Zipping the .app for submission"
	rm -f dist/tokymaker-mcp.zip
	ditto -c -k --keepParent "$(APP)" dist/tokymaker-mcp.zip
	@echo "==> Submitting to Apple notary service (waits for the scan; ~2-10 min)"
	xcrun notarytool submit dist/tokymaker-mcp.zip --keychain-profile "$(NOTARY_PROFILE)" --wait
	@echo "==> Stapling the ticket onto the .app"
	xcrun stapler staple "$(APP)"
	@echo "==> Verify — should now say 'accepted, source=Notarized Developer ID'"
	spctl --assess --type execute --verbose "$(APP)"
	@echo "==> Notarized. The downloaded .app will open with no Gatekeeper warning."

# --- PyPI wheel (Phase 0) ---------------------------------------------------
# Self-contained wheel with the KB + minimal Blockly bundled. See
# scripts/build_wheel.sh. Upload (you, with a PyPI token):
#   python -m twine upload dist/tokymaker_mcp-*.whl dist/tokymaker_mcp-*.tar.gz
wheel:
	bash scripts/build_wheel.sh

# --- Distributable DMG (Phase 0) --------------------------------------------
# Drag-to-install image of the signed (notarize FIRST) .app. Order:
#   make app && make notarize && make dmg
dmg:
	bash scripts/make_dmg.sh

clean:
	rm -rf build dist $(APP_BUILD)/build $(APP_BUILD)/dist \
		src/tokymaker_mcp/kb src/tokymaker_mcp/generator/blockly_min

test:
	.venv/bin/pytest -q
