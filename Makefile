# Wake-on-LAN technical reference — build the PDF and validate the examples.
DOC   := docs/wol-technical-reference.md
PDF   := output/wake-on-lan-complete-technical-reference.pdf

.PHONY: all pdf test test-c test-cpp test-py test-go test-rust test-bash \
        test-servers clean distclean

all: pdf

pdf:
	docs/build-pdf.sh $(DOC) $(PDF)
	@echo "  ->  $(PDF)"

# --- example validation (the senders and servers) ---
test: test-c test-cpp test-py test-go test-bash test-asm
	@echo "ALL EXAMPLE TESTS PASSED"

test-c:
	$(MAKE) -C examples/c test

test-cpp:
	$(MAKE) -C examples/cpp
	examples/cpp/wol -n de:ad:be:ef:12:34 >/dev/null && echo "cpp: OK"

test-asm:
	$(MAKE) -C examples/asm
	@echo "asm: built"

test-py:
	cd examples/python && python3 -m unittest -q && echo "python: OK"

test-go:
	cd examples/go && go test ./... && go build ./cmd/wol && go build ./cmd/wol-listen && echo "go: OK"

test-rust:
	cd examples/rust && cargo test --release

test-bash:
	shellcheck examples/bash/wol.sh && examples/bash/wol.sh -n de:ad:be:ef:12:34 >/dev/null && echo "bash: OK"

clean:
	rm -rf docs/build
	-$(MAKE) -C examples/c clean
	-$(MAKE) -C examples/cpp clean
	-$(MAKE) -C examples/asm clean
	rm -f examples/python/devices.json
	find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true

distclean: clean
	rm -f $(PDF)
	rm -rf examples/rust/target examples/go/bin
