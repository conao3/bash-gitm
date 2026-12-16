.PHONY: all
all:

.PHONY: test
test:
	bash -n gitm
	python3 -B -m unittest discover -s tests -v

.PHONY: fmt
fmt:
	nix fmt
