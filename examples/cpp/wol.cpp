// wol.cpp - a Wake-on-LAN Magic Packet sender in modern C++ (C++17).
//
// Demonstrates RAII around the POSIX socket, std::array/std::vector for the
// packet, and structured error handling with exceptions at the boundary.
//
//   wol 00:11:22:33:44:55
//   wol -b 192.168.1.255 -p 7 -s aa:bb:cc:dd 00:11:22:33:44:55
//   wol -n 00:11:22:33:44:55        # dry run
//
// Build: g++ -std=c++17 -O2 -Wall -o wol wol.cpp
#include <arpa/inet.h>
#include <sys/socket.h>
#include <unistd.h>

#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

namespace wol {

using Mac = std::array<std::uint8_t, 6>;

std::vector<std::uint8_t> parse_hex_bytes(const std::string& s, std::initializer_list<size_t> want) {
    std::vector<std::uint8_t> out;
    size_t i = 0;
    while (i < s.size()) {
        if (i + 2 > s.size()) throw std::invalid_argument("odd hex digit");
        auto hv = [](char c) -> int {
            if (c >= '0' && c <= '9') return c - '0';
            if (c >= 'a' && c <= 'f') return c - 'a' + 10;
            if (c >= 'A' && c <= 'F') return c - 'A' + 10;
            return -1;
        };
        int hi = hv(s[i]), lo = hv(s[i + 1]);
        if (hi < 0 || lo < 0) throw std::invalid_argument("invalid hex byte");
        out.push_back(static_cast<std::uint8_t>((hi << 4) | lo));
        i += 2;
        if (i < s.size() && (s[i] == ':' || s[i] == '-')) ++i;
    }
    bool ok = false;
    for (size_t w : want) ok = ok || out.size() == w;
    if (!ok) throw std::invalid_argument("unexpected byte count");
    return out;
}

Mac parse_mac(const std::string& s) {
    auto v = parse_hex_bytes(s, {6});
    Mac m{};
    std::copy(v.begin(), v.end(), m.begin());
    return m;
}

std::vector<std::uint8_t> build(const Mac& mac, const std::vector<std::uint8_t>& secureon = {}) {
    std::vector<std::uint8_t> pkt;
    pkt.reserve(102 + secureon.size());
    pkt.insert(pkt.end(), 6, 0xFF);
    for (int i = 0; i < 16; ++i) pkt.insert(pkt.end(), mac.begin(), mac.end());
    if (secureon.size() == 4 || secureon.size() == 6)
        pkt.insert(pkt.end(), secureon.begin(), secureon.end());
    return pkt;
}

// RAII wrapper over a UDP broadcast socket.
class UdpBroadcaster {
public:
    UdpBroadcaster() : fd_(::socket(AF_INET, SOCK_DGRAM, 0)) {
        if (fd_ < 0) throw std::runtime_error("socket() failed");
        int on = 1;
        if (::setsockopt(fd_, SOL_SOCKET, SO_BROADCAST, &on, sizeof on) < 0)
            throw std::runtime_error("SO_BROADCAST failed");
    }
    ~UdpBroadcaster() { if (fd_ >= 0) ::close(fd_); }
    UdpBroadcaster(const UdpBroadcaster&) = delete;
    UdpBroadcaster& operator=(const UdpBroadcaster&) = delete;

    void send(const std::vector<std::uint8_t>& pkt, const std::string& ip, std::uint16_t port) {
        sockaddr_in dst{};
        dst.sin_family = AF_INET;
        dst.sin_port = htons(port);
        if (::inet_pton(AF_INET, ip.c_str(), &dst.sin_addr) != 1)
            throw std::invalid_argument("bad destination address");
        auto n = ::sendto(fd_, pkt.data(), pkt.size(), 0,
                          reinterpret_cast<sockaddr*>(&dst), sizeof dst);
        if (n != static_cast<ssize_t>(pkt.size())) throw std::runtime_error("sendto failed");
    }

private:
    int fd_;
};

}  // namespace wol

int main(int argc, char** argv) {
    std::string bcast = "255.255.255.255";
    std::uint16_t port = 9;
    std::optional<std::string> secureon;
    bool dry = false;
    std::vector<std::string> macs;

    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "-b" && i + 1 < argc) bcast = argv[++i];
        else if (a == "-p" && i + 1 < argc) port = static_cast<std::uint16_t>(std::stoi(argv[++i]));
        else if (a == "-s" && i + 1 < argc) secureon = argv[++i];
        else if (a == "-n") dry = true;
        else macs.push_back(a);
    }
    if (macs.empty()) {
        std::cerr << "usage: wol [-b bcast] [-p port] [-s secureon] [-n] MAC\n";
        return 2;
    }

    try {
        std::vector<std::uint8_t> pw;
        if (secureon) pw = wol::parse_hex_bytes(*secureon, {4, 6});

        wol::UdpBroadcaster sock;  // constructed once; RAII-closed at scope end
        int rc = 0;
        for (const auto& macStr : macs) {
            try {
                auto pkt = wol::build(wol::parse_mac(macStr), pw);
                if (dry) {
                    std::cout << "# " << pkt.size() << " bytes for " << macStr
                              << " -> " << bcast << ":" << port << "\n";
                    for (size_t i = 0; i < pkt.size(); ++i)
                        std::printf("%02x%c", pkt[i], i + 1 == pkt.size() ? '\n' : ' ');
                } else {
                    sock.send(pkt, bcast, port);
                    std::cout << "sent " << pkt.size() << "-byte magic packet for "
                              << macStr << " to " << bcast << ":" << port << "\n";
                }
            } catch (const std::exception& e) {
                std::cerr << "error for " << macStr << ": " << e.what() << "\n";
                rc = 1;
            }
        }
        return rc;
    } catch (const std::exception& e) {
        std::cerr << "fatal: " << e.what() << "\n";
        return 1;
    }
}
