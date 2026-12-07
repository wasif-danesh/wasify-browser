use wasify_adblock::{request_type, Decision, Engine};

const LIST: &str = "\
! a tiny list in EasyList syntax
||ads.example.com^
/banner/*/ad.
||tracker.example.net^$third-party
@@||ads.example.com/allowed.js
||cdn.example.org/blocked.js$script
";

const PAGE: &str = "https://news.example.org/story";

#[test]
fn blocks_listed_hosts() {
    let engine = Engine::from_lists([LIST]);
    assert_eq!(engine.check("https://ads.example.com/x.js", PAGE, "script", "GET"), Decision::Block);
    assert_eq!(engine.check("https://news.example.org/banner/top/ad.png", PAGE, "image", "GET"), Decision::Block);
}

#[test]
fn allows_ordinary_requests() {
    let engine = Engine::from_lists([LIST]);
    assert_eq!(engine.check("https://news.example.org/app.js", PAGE, "script", "GET"), Decision::Allow);
    assert_eq!(engine.check("https://images.example.org/cat.jpg", PAGE, "image", "GET"), Decision::Allow);
}

#[test]
fn exceptions_win() {
    let engine = Engine::from_lists([LIST]);
    assert_eq!(engine.check("https://ads.example.com/allowed.js", PAGE, "script", "GET"), Decision::Allow);
}

#[test]
fn third_party_rule_needs_another_site() {
    let engine = Engine::from_lists([LIST]);
    assert_eq!(engine.check("https://tracker.example.net/t.gif", PAGE, "image", "GET"), Decision::Block);
    assert_eq!(
        engine.check("https://tracker.example.net/t.gif", "https://tracker.example.net/", "image", "GET"),
        Decision::Allow
    );
}

#[test]
fn type_options_follow_chromium_destinations() {
    let engine = Engine::from_lists([LIST]);
    assert_eq!(engine.check("https://cdn.example.org/blocked.js", PAGE, "script", "GET"), Decision::Block);
    assert_eq!(engine.check("https://cdn.example.org/blocked.js", PAGE, "image", "GET"), Decision::Allow);
    assert_eq!(request_type("iframe"), "subdocument");
    assert_eq!(request_type("empty"), "xmlhttprequest");
    assert_eq!(request_type("something-new"), "other");
}

#[test]
fn unreadable_urls_are_allowed() {
    let engine = Engine::from_lists([LIST]);
    assert_eq!(engine.check("not a url", PAGE, "script", "GET"), Decision::Allow);
}

#[test]
fn serialized_engine_decides_the_same() {
    let engine = Engine::from_lists([LIST]);
    let loaded = Engine::from_serialized(&engine.serialize()).expect("loads");
    for (url, destination) in [
        ("https://ads.example.com/x.js", "script"),
        ("https://ads.example.com/allowed.js", "script"),
        ("https://news.example.org/app.js", "script"),
        ("https://tracker.example.net/t.gif", "image"),
    ] {
        assert_eq!(loaded.check(url, PAGE, destination, "GET"), engine.check(url, PAGE, destination, "GET"), "{url}");
    }
}

#[test]
fn damaged_engine_is_refused() {
    assert!(Engine::from_serialized(b"not an engine").is_err());
}
