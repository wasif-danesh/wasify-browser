//! `wasify-adblock`: build and try the ad blocking engine from the command line.
//!
//!     wasify-adblock compile --out engine.dat LIST.txt [LIST.txt ...]
//!     wasify-adblock check --engine engine.dat URL [SOURCE_URL] [DESTINATION]
//!
//! `compile` runs at build time to make the serialized engine shipped with the browser.

use std::process::ExitCode;

use wasify_adblock::{Decision, Engine};

fn usage() -> ExitCode {
    eprintln!(
        "usage:\n  wasify-adblock compile --out ENGINE LIST [LIST ...]\n  \
         wasify-adblock check --engine ENGINE URL [SOURCE_URL] [DESTINATION]"
    );
    ExitCode::from(2)
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [cmd, flag, out, lists @ ..] if cmd == "compile" && flag == "--out" && !lists.is_empty() => {
            let mut texts = Vec::new();
            for path in lists {
                match std::fs::read_to_string(path) {
                    Ok(text) => texts.push(text),
                    Err(e) => {
                        eprintln!("cannot read {path}: {e}");
                        return ExitCode::FAILURE;
                    }
                }
            }
            let engine = Engine::from_lists(texts);
            let bytes = engine.serialize();
            if let Err(e) = std::fs::write(out, &bytes) {
                eprintln!("cannot write {out}: {e}");
                return ExitCode::FAILURE;
            }
            println!("{} lists -> {out} ({} bytes)", lists.len(), bytes.len());
            ExitCode::SUCCESS
        }
        [cmd, flag, engine_path, rest @ ..] if cmd == "check" && flag == "--engine" && !rest.is_empty() && rest.len() <= 3 => {
            let bytes = match std::fs::read(engine_path) {
                Ok(b) => b,
                Err(e) => {
                    eprintln!("cannot read {engine_path}: {e}");
                    return ExitCode::FAILURE;
                }
            };
            let engine = match Engine::from_serialized(&bytes) {
                Ok(e) => e,
                Err(e) => {
                    eprintln!("{e}");
                    return ExitCode::FAILURE;
                }
            };
            let url = &rest[0];
            let source = rest.get(1).map(String::as_str).unwrap_or("");
            let destination = rest.get(2).map(String::as_str).unwrap_or("script");
            match engine.check(url, source, destination, "GET") {
                Decision::Allow => println!("allow {url}"),
                Decision::Block => println!("block {url}"),
                Decision::Redirect(to) => println!("redirect {url} -> {}", &to[..to.len().min(60)]),
            }
            ExitCode::SUCCESS
        }
        _ => usage(),
    }
}
