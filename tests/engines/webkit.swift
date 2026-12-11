// Opens a page in WKWebView, the engine the Mac app runs in, runs a script, prints window.__out and saves a picture.
// usage: webkit <url> <out.png> <script> [width height]. The script sets window.__out when it is done (up to 60 s).
import Cocoa
import WebKit

let a = CommandLine.arguments
let w = a.count > 4 ? Double(a[4])! : 1280, h = a.count > 5 ? Double(a[5])! : 820
// the window is never shown, so WebKit holds animations at their first frame: the script turns them off
let still = "document.head.append(Object.assign(document.createElement('style'),{textContent:'*,*::before,*::after{animation:none!important;transition:none!important}'}));"

func done(_ v: WKWebView, _ out: String) {
  print(out)
  v.takeSnapshot(with: WKSnapshotConfiguration()) { img, _ in
    if let img = img, let t = img.tiffRepresentation, let rep = NSBitmapImageRep(data: t) {
      try? rep.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: a[2]))
    }
    exit(0)
  }
}
func wait(_ v: WKWebView, _ left: Int) {
  v.evaluateJavaScript("window.__out || ''") { r, _ in
    let s = (r as? String) ?? ""
    if !s.isEmpty || left == 0 { done(v, s) } else {
      DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { wait(v, left - 1) }
    }
  }
}
class D: NSObject, WKNavigationDelegate {
  func webView(_ v: WKWebView, didFinish n: WKNavigation!) {
    v.evaluateJavaScript(still + a[3] + ";1") { _, e in
      if let e = e { print("script error:", e); exit(2) }
      wait(v, 240)
    }
  }
}
let app = NSApplication.shared
let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: w, height: h), styleMask: [.borderless], backing: .buffered, defer: false)
let v = WKWebView(frame: win.contentView!.bounds)
win.contentView!.addSubview(v)
let d = D()
v.navigationDelegate = d
v.load(URLRequest(url: URL(string: a[1])!))
DispatchQueue.main.asyncAfter(deadline: .now() + 90) { print("timeout"); exit(1) }
app.run()
