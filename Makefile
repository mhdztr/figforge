APPIMAGE := $(wildcard figma-desktop-*.AppImage)

.PHONY: build build-deb build-rpm build-appimage run run-debug clean url test lint smoke check checksums

build: build-appimage

build-deb:
	./build.sh --build deb --clean no

build-rpm:
	./build.sh --build rpm --clean no

build-appimage:
	./build.sh --build appimage --clean no

run:
ifndef APPIMAGE
	$(error No AppImage found. Run 'make build' first)
endif
	./$(APPIMAGE)

run-debug:
ifndef APPIMAGE
	$(error No AppImage found. Run 'make build' first)
endif
	FIGMA_DEBUG=1 ./$(APPIMAGE)

checksums:
	./scripts/release-checksums.sh > SHA256SUMS
	@cat SHA256SUMS

clean:
	rm -rf build/
	rm -f figma-desktop-*.AppImage
	rm -f figma-desktop_*.deb
	rm -f figma-desktop-*.rpm
	rm -f SHA256SUMS

test:
	node --test scripts/tests/*.test.js scripts/font-enum/tests/*.test.js

lint:
	bash -n build.sh figma-version-tool.sh scripts/*.sh scripts/tests/*.sh
	shellcheck -x figma-version-tool.sh scripts/figma-version-common.sh scripts/launcher-common.sh scripts/check-version-drift.sh

smoke:
	bash scripts/tests/appimage-smoke.sh

check: lint test

url:
	./figma-version-tool.sh
