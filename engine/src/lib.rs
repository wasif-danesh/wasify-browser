//! Wasify Browser's ad blocking engine: a thin layer over Brave's adblock-rust.
//!
//! The browser keeps one [`Engine`], built at build time from the filter lists in
//! `filters/lists.json` and shipped serialized next to the binary. For each request the browser
//! asks [`Engine::check`] and blocks, redirects or lets it through.
//!
//! In the browser this crate is built by Chromium's own Rust toolchain and called from C++
//! through a `cxx` bridge (stage B2). Here it is also built with plain cargo, so it can be
//! developed and tested on any machine.

use adblock::lists::{FilterSet, ParseOptions};
use adblock::request::Request;

/// What to do with one request.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Decision {
    /// Let it through.
    Allow,
    /// Cancel it (the page sees `net::ERR_BLOCKED_BY_CLIENT`).
    Block,
    /// Serve this replacement instead (a `data:` URL from adblock-rust's resources).
    Redirect(String),
}

/// Why an engine could not be made.
#[derive(Debug)]
pub enum Error {
    /// The serialized engine is damaged or from an incompatible adblock-rust version.
    BadSerializedEngine(String),
}

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Error::BadSerializedEngine(why) => write!(f, "serialized engine cannot be loaded: {why}"),
        }
    }
}

impl std::error::Error for Error {}

/// The ad blocking engine.
pub struct Engine {
    inner: adblock::Engine,
}

impl Engine {
    /// Build an engine from the text of one or more filter lists (EasyList syntax).
    pub fn from_lists<I, S>(lists: I) -> Self
    where
        I: IntoIterator<Item = S>,
        S: Into<String>,
    {
        let mut set = FilterSet::new(false);
        for list in lists {
            set.add_filter_list(list.into(), ParseOptions::default());
        }
        Engine { inner: adblock::Engine::new_with_filter_set(set) }
    }

    /// Load an engine made earlier by [`Engine::serialize`].
    pub fn from_serialized(bytes: &[u8]) -> Result<Self, Error> {
        let mut inner = adblock::Engine::default();
        inner
            .deserialize(bytes)
            .map_err(|e| Error::BadSerializedEngine(format!("{e:?}")))?;
        Ok(Engine { inner })
    }

    /// The engine as bytes, to ship with the browser and load fast at start-up.
    pub fn serialize(&self) -> Vec<u8> {
        self.inner.serialize()
    }

    /// Decide one request.
    ///
    /// * `url`: the requested URL.
    /// * `source_url`: the URL of the page that made the request (empty for a top-level load).
    /// * `destination`: Chromium's request destination name (`script`, `image`, `iframe`, ...);
    ///   see [`request_type`].
    /// * `method`: the HTTP method (`GET`, `POST`, ...).
    ///
    /// URLs the engine cannot read (no host, unusual scheme) are allowed.
    pub fn check(&self, url: &str, source_url: &str, destination: &str, method: &str) -> Decision {
        let Ok(request) = Request::new(url, source_url, request_type(destination), method) else {
            return Decision::Allow;
        };
        let result = self.inner.check_network_request(&request);
        if let Some(redirect) = result.redirect {
            return Decision::Redirect(redirect);
        }
        if result.should_block() {
            Decision::Block
        } else {
            Decision::Allow
        }
    }
}

/// adblock-rust's request type for a Chromium request destination
/// (`network::mojom::RequestDestination`, as its lower-case name).
pub fn request_type(destination: &str) -> &'static str {
    match destination {
        "document" => "document",
        "iframe" | "frame" | "fencedframe" => "subdocument",
        "script" | "worker" | "sharedworker" | "serviceworker" | "audioworklet" | "paintworklet"
        | "json" | "webidentity" | "sharedstorageworklet" => "script",
        "style" | "xslt" => "stylesheet",
        "image" => "image",
        "font" => "font",
        "audio" | "video" | "track" => "media",
        "object" | "embed" => "object",
        "empty" => "xmlhttprequest", // fetch() and XMLHttpRequest
        "websocket" => "websocket",
        "report" | "ping" => "ping",
        _ => "other",
    }
}
