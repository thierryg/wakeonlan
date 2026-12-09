//! wol - a Wake-on-LAN Magic Packet sender in Rust.
//!
//! Builds a 102-byte Magic Packet (6x 0xFF + 16x the target MAC, + optional
//! SecureOn password) and sends it as a UDP broadcast datagram.
//!
//!   wol 00:11:22:33:44:55
//!   wol -b 192.168.1.255 -p 7 00:11:22:33:44:55
//!   wol -s aa:bb:cc:dd 00:11:22:33:44:55
//!   wol -n 00:11:22:33:44:55        # dry run
//!
//! Cross-compile: rustup target add aarch64-unknown-linux-gnu;
//!                cargo build --release --target aarch64-unknown-linux-gnu
use clap::Parser;
use std::net::{SocketAddr, UdpSocket};
use std::process::ExitCode;

#[derive(Parser)]
#[command(about = "Wake-on-LAN Magic Packet sender")]
struct Args {
    /// Target MAC address(es), e.g. 00:11:22:33:44:55
    macs: Vec<String>,
    /// Broadcast / destination IPv4
    #[arg(short, long, default_value = "255.255.255.255")]
    broadcast: String,
    /// UDP port
    #[arg(short, long, default_value_t = 9)]
    port: u16,
    /// SecureOn password (4 or 6 hex bytes)
    #[arg(short, long)]
    secureon: Option<String>,
    /// Dry run: print the packet, do not send
    #[arg(short = 'n', long)]
    dry_run: bool,
}

fn parse_hex_bytes(s: &str, want: &[usize]) -> Result<Vec<u8>, String> {
    let parts: Vec<&str> = s.split([':', '-']).collect();
    if !want.contains(&parts.len()) {
        return Err(format!("expected {want:?} bytes, got {}", parts.len()));
    }
    parts
        .iter()
        .map(|p| u8::from_str_radix(p, 16).map_err(|_| format!("invalid hex byte {p:?}")))
        .collect()
}

fn parse_mac(s: &str) -> Result<[u8; 6], String> {
    let v = parse_hex_bytes(s, &[6])?;
    Ok(v.try_into().unwrap())
}

/// Build the Magic Packet: 6x 0xFF, mac x16, then optional SecureOn.
fn build_packet(mac: &[u8; 6], secureon: Option<&[u8]>) -> Vec<u8> {
    let mut pkt = Vec::with_capacity(102 + 6);
    pkt.extend_from_slice(&[0xFF; 6]);
    for _ in 0..16 {
        pkt.extend_from_slice(mac);
    }
    if let Some(pw) = secureon {
        if pw.len() == 4 || pw.len() == 6 {
            pkt.extend_from_slice(pw);
        }
    }
    pkt
}

fn send(pkt: &[u8], broadcast: &str, port: u16) -> std::io::Result<()> {
    let sock = UdpSocket::bind("0.0.0.0:0")?;
    sock.set_broadcast(true)?;
    let addr: SocketAddr = format!("{broadcast}:{port}")
        .parse()
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::InvalidInput, "bad address"))?;
    sock.send_to(pkt, addr)?;
    Ok(())
}

fn main() -> ExitCode {
    let args = Args::parse();
    if args.macs.is_empty() {
        eprintln!("error: give at least one MAC address");
        return ExitCode::from(2);
    }
    let pw = match &args.secureon {
        Some(s) => match parse_hex_bytes(s, &[4, 6]) {
            Ok(b) => Some(b),
            Err(e) => {
                eprintln!("error: SecureOn: {e}");
                return ExitCode::from(2);
            }
        },
        None => None,
    };

    let mut rc = ExitCode::SUCCESS;
    for mac_str in &args.macs {
        let mac = match parse_mac(mac_str) {
            Ok(m) => m,
            Err(e) => {
                eprintln!("error: invalid MAC {mac_str:?}: {e}");
                rc = ExitCode::FAILURE;
                continue;
            }
        };
        let pkt = build_packet(&mac, pw.as_deref());
        if args.dry_run {
            let hex: Vec<String> = pkt.iter().map(|b| format!("{b:02x}")).collect();
            println!("# {} bytes for {mac_str} -> {}:{}", pkt.len(), args.broadcast, args.port);
            println!("{}", hex.join(" "));
        } else if let Err(e) = send(&pkt, &args.broadcast, args.port) {
            eprintln!("error sending to {mac_str}: {e}");
            rc = ExitCode::FAILURE;
        } else {
            println!("sent {}-byte magic packet for {mac_str} to {}:{}",
                     pkt.len(), args.broadcast, args.port);
        }
    }
    rc
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn packet_structure() {
        let mac = parse_mac("de:ad:be:ef:12:34").unwrap();
        let pkt = build_packet(&mac, None);
        assert_eq!(pkt.len(), 102);
        assert_eq!(&pkt[..6], &[0xFF; 6]);
        for rep in 0..16 {
            assert_eq!(&pkt[6 + rep * 6..12 + rep * 6], &mac);
        }
    }

    #[test]
    fn mac_validation() {
        assert!(parse_mac("00:11:22:33:44").is_err());
        assert!(parse_mac("zz:11:22:33:44:55").is_err());
        assert!(parse_mac("aa-bb-cc-dd-ee-ff").is_ok());
    }

    #[test]
    fn secureon_lengths() {
        let mac = parse_mac("de:ad:be:ef:12:34").unwrap();
        let pw4 = parse_hex_bytes("11:22:33:44", &[4, 6]).unwrap();
        assert_eq!(build_packet(&mac, Some(&pw4)).len(), 106);
        assert!(parse_hex_bytes("11:22:33", &[4, 6]).is_err());
    }
}
