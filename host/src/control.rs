//! The control socket: one JSON request per line in, one JSON reply per line out.
//! greyctl, scripts, FreeCAD bridge, and the configurator use it to query status, raise alerts, and colour keys.

use std::fs::{self, Permissions};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::os::unix::fs::PermissionsExt;
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Arc;
use std::thread;
use std::time::Duration;

use serde::Deserialize;
use serde_json::{json, Value};

use crate::protocol::{self as proto, parse_rgb, Alert, Frame, Level, Pattern, KEYS};

pub const CONTROL_TIMEOUT: Duration = Duration::from_secs(2);
pub const MAX_REQUEST_BYTES: usize = 4096;
pub const MAX_CLIENTS: usize = 16;

#[derive(Debug, Deserialize, PartialEq)]
#[serde(tag = "cmd", rename_all = "lowercase", deny_unknown_fields)]
pub enum Request {
    Alert {
        level: Level,
        #[serde(default)]
        text: String,
        #[serde(default)]
        timeout: u16,
        color: Option<String>,
        pattern: Option<Pattern>,
    },
    Clear,
    /// Colour `keys` (0-8, row by row); no colour gives them back to the RGB effect.
    Keys {
        keys: Vec<u8>,
        color: Option<String>,
    },
    /// `app` says what it is doing (FreeCAD: "Sketcher"); no `state` clears it.
    State {
        app: String,
        #[serde(default)]
        state: Option<String>,
    },
    Status,
}

struct ClientSlot(Arc<AtomicUsize>);

impl Drop for ClientSlot {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::SeqCst);
    }
}

pub fn socket_path() -> PathBuf {
    match std::env::var_os("XDG_RUNTIME_DIR") {
        Some(dir) => PathBuf::from(dir).join("greyd.sock"),
        None => std::env::temp_dir().join(format!("greyd-{}.sock", std::env::var("USER").unwrap_or_default())),
    }
}

/// Bind the control socket exclusively with owner-only (`0600`) permissions, replacing any stale file.
pub fn bind_listener(path: &Path) -> io::Result<UnixListener> {
    if UnixStream::connect(path).is_ok() {
        return Err(io::Error::new(
            io::ErrorKind::AddrInUse,
            format!("{} is taken: greyd already runs", path.display()),
        ));
    }
    let _ = fs::remove_file(path);
    let listener = UnixListener::bind(path)?;
    fs::set_permissions(path, Permissions::from_mode(0o600))?;
    Ok(listener)
}

/// Handle a single control client with read/write deadlines and a strict line-length cap.
pub fn serve_client_with<F>(mut stream: UnixStream, timeout: Duration, max_bytes: usize, handle: F) -> io::Result<()>
where
    F: FnOnce(Request) -> io::Result<Value>,
{
    stream.set_read_timeout(Some(timeout))?;
    stream.set_write_timeout(Some(timeout))?;

    let mut line = String::new();
    let mut limited = BufReader::new((&stream).take(max_bytes as u64 + 1));
    limited.read_line(&mut line)?;
    if line.is_empty() {
        return Ok(());
    }
    let reply = if line.len() > max_bytes && !line.ends_with('\n') {
        json!({"ok": false, "error": format!("request too large (max {max_bytes} bytes)")})
    } else {
        match serde_json::from_str::<Request>(&line) {
            Ok(req) => handle(req)?,
            Err(e) => json!({"ok": false, "error": format!("bad request: {e}")}),
        }
    };
    writeln!(stream, "{reply}")
}

/// Spawn a non-blocking control-socket accept loop with bounded concurrent client workers.
pub fn spawn_server_with<F>(listener: UnixListener, timeout: Duration, max_bytes: usize, handle: F)
where
    F: Fn(Request) -> io::Result<Value> + Send + Sync + 'static,
{
    let active = Arc::new(AtomicUsize::new(0));
    let handle = Arc::new(handle);
    thread::spawn(move || {
        for mut stream in listener.incoming().flatten() {
            let prev = active.fetch_add(1, Ordering::SeqCst);
            let slot = ClientSlot(Arc::clone(&active));
            if prev >= MAX_CLIENTS {
                let _ = stream.set_write_timeout(Some(timeout));
                let _ = writeln!(stream, "{}", json!({"ok": false, "error": "too many concurrent control clients"}));
                drop(slot);
                continue;
            }
            let handle = Arc::clone(&handle);
            thread::spawn(move || {
                let _slot = slot;
                if let Err(e) = serve_client_with(stream, timeout, max_bytes, |req| handle(req)) {
                    eprintln!("greyd: control client: {e}");
                }
            });
        }
    });
}

/// The frame for a request that goes to the pad; None for Status and State, which the bridge answers.
pub fn frame_for(req: &Request) -> Result<Option<Frame>, String> {
    let color = |c: &Option<String>| c.as_deref().map(parse_rgb).transpose();
    Ok(Some(match req {
        Request::Alert { level, text, timeout, color: c, pattern } => proto::alert(&Alert {
            level: *level,
            // an error should be noticed from across the room
            pattern: pattern.unwrap_or(if *level == Level::Error { Pattern::Blink } else { Pattern::Solid }),
            color: color(c)?,
            timeout_s: *timeout,
            text: text.clone(),
        }),
        Request::Clear => proto::alert(&Alert {
            level: Level::Clear,
            pattern: Pattern::Solid,
            color: None,
            timeout_s: 0,
            text: String::new(),
        }),
        Request::Keys { keys, color: c } => {
            if let Some(k) = keys.iter().find(|&&k| k as usize >= KEYS) {
                return Err(format!("key {k} is not 0-{}", KEYS - 1));
            }
            proto::key_leds(keys.iter().fold(0u16, |m, &k| m | 1 << k), color(c)?)
        }
        Request::Status | Request::State { .. } => return Ok(None),
    }))
}

/// Send one request line to greyd and return its reply line.
pub fn call(request: &Value) -> io::Result<Value> {
    let path = socket_path();
    let mut stream = UnixStream::connect(&path)
        .map_err(|e| io::Error::new(e.kind(), format!("{}: {e} (is greyd running?)", path.display())))?;
    stream.set_read_timeout(Some(CONTROL_TIMEOUT))?;
    stream.set_write_timeout(Some(CONTROL_TIMEOUT))?;
    writeln!(stream, "{request}")?;
    let mut line = String::new();
    BufReader::new(stream).read_line(&mut line)?;
    Ok(serde_json::from_str(&line)?)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::Instant;

    fn req(json: &str) -> Request {
        serde_json::from_str(json).unwrap()
    }

    fn temp_sock(name: &str) -> PathBuf {
        let path = std::env::temp_dir().join(format!("greyd-ctl-{name}-{}.sock", std::process::id()));
        let _ = fs::remove_file(&path);
        path
    }

    #[test]
    fn alert_defaults() {
        let f = frame_for(&req(r#"{"cmd":"alert","level":"error","text":"CI red"}"#)).unwrap().unwrap();
        assert_eq!((f[2], f[3]), (Level::Error as u8, Pattern::Blink as u8));
        let f = frame_for(&req(r##"{"cmd":"alert","level":"info","color":"#0000ff","timeout":3}"##)).unwrap().unwrap();
        assert_eq!((f[3], &f[4..7], f[7]), (Pattern::Solid as u8, &[0u8, 0, 0xff][..], 3));
    }

    #[test]
    fn keys_mask_and_bounds() {
        let f = frame_for(&req(r##"{"cmd":"keys","keys":[0,8],"color":"#ff0000"}"##)).unwrap().unwrap();
        assert_eq!(f, proto::key_leds(0x101, Some([0xff, 0, 0])));
        assert!(frame_for(&req(r#"{"cmd":"keys","keys":[9]}"#)).unwrap_err().contains("not 0-8"));
        assert!(frame_for(&req(r##"{"cmd":"keys","keys":[1],"color":"red"}"##)).is_err());
    }

    #[test]
    fn state_requests() {
        let set = req(r#"{"cmd":"state","app":"freecad","state":"Sketcher"}"#);
        assert_eq!(set, Request::State { app: "freecad".into(), state: Some("Sketcher".into()) });
        let cleared = Request::State { app: "freecad".into(), state: None };
        assert_eq!(req(r#"{"cmd":"state","app":"freecad","state":null}"#), cleared);
        assert_eq!(req(r#"{"cmd":"state","app":"freecad"}"#), cleared);
        assert!(serde_json::from_str::<Request>(r#"{"cmd":"state","state":"Sketcher"}"#).is_err(), "no app");
        assert_eq!(frame_for(&set).unwrap(), None);
    }

    #[test]
    fn rejects_unknown_requests() {
        assert!(serde_json::from_str::<Request>(r#"{"cmd":"reboot"}"#).is_err());
        assert_eq!(frame_for(&Request::Status).unwrap(), None);
    }

    #[test]
    fn stalled_client_does_not_block_concurrent_requests_and_socket_is_owner_only() {
        let path = temp_sock("stalled");
        let listener = bind_listener(&path).unwrap();
        let mode = fs::metadata(&path).unwrap().permissions().mode() & 0o777;
        assert_eq!(mode, 0o600, "control socket must be owner-only");

        spawn_server_with(listener, Duration::from_millis(150), 256, |req| {
            Ok(json!({"ok": true, "echo": matches!(req, Request::Status)}))
        });

        // Client 1 connects and stalls mid-line without sending a newline.
        let mut stalled = UnixStream::connect(&path).unwrap();
        stalled.write_all(br#"{"cmd":"sta"#).unwrap();

        // Client 2 connects immediately while Client 1 is still open and must not be blocked.
        let started = Instant::now();
        let mut fast = UnixStream::connect(&path).unwrap();
        writeln!(fast, r#"{{"cmd":"status"}}"#).unwrap();
        let mut reply_line = String::new();
        BufReader::new(fast).read_line(&mut reply_line).unwrap();
        assert!(started.elapsed() < Duration::from_millis(120), "healthy client was blocked by stalled peer");
        let reply: Value = serde_json::from_str(&reply_line).unwrap();
        assert_eq!(reply, json!({"ok": true, "echo": true}));

        let _ = fs::remove_file(&path);
    }

    #[test]
    fn rejects_oversized_request_line() {
        let path = temp_sock("oversized");
        let listener = bind_listener(&path).unwrap();
        spawn_server_with(listener, Duration::from_millis(500), 128, |_| Ok(json!({"ok": true})));

        let mut client = UnixStream::connect(&path).unwrap();
        let payload = "a".repeat(300);
        client.write_all(payload.as_bytes()).unwrap();
        let mut reply_line = String::new();
        BufReader::new(client).read_line(&mut reply_line).unwrap();
        let reply: Value = serde_json::from_str(&reply_line).unwrap();
        assert_eq!(reply["ok"], false);
        assert!(reply["error"].as_str().unwrap().contains("request too large"));

        let _ = fs::remove_file(&path);
    }
}
