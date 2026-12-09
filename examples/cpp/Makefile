# Build the C++ Wake-on-LAN sender (C++17, POSIX sockets, RAII).
CXX      ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra
.PHONY: all clean
all: wol
wol: wol.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<
clean:
	rm -f wol
