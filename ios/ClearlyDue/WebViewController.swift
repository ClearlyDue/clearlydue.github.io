import UIKit
import WebKit

/// ClearlyDue for iPhone and iPad: the same web app as clearlydue.com/app, bundled in the app and served from
/// app://clearlydue/app/ so students and payments stay on this device. window.ClearlyDueNative lets the page
/// save or share files (PDF receipts, backups, CSV), print and open links.
final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {
    static let cream = UIColor(red: 251 / 255, green: 248 / 255, blue: 243 / 255, alpha: 1)
    private static let start = URL(string: "app://clearlydue/app/")!
    private static let site = "https://clearlydue.com"
    private var web: WKWebView!

    override func loadView() {
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(BundleSchemeHandler(), forURLScheme: "app")
        config.websiteDataStore = .default()
        let bridge = """
        window.ClearlyDueNative = {
          platform: 'ios',
          save: function (n, m, b) { webkit.messageHandlers.cd.postMessage({ a: 'save', n: n, m: m, b: b }); },
          share: function (n, m, b) { webkit.messageHandlers.cd.postMessage({ a: 'save', n: n, m: m, b: b }); },
          print: function () { webkit.messageHandlers.cd.postMessage({ a: 'print' }); },
          open: function (u) { webkit.messageHandlers.cd.postMessage({ a: 'open', u: String(u) }); }
        };
        """
        config.userContentController.addUserScript(WKUserScript(source: bridge, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        config.userContentController.add(WeakHandler(self), name: "cd")
        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.isOpaque = false
        web.backgroundColor = Self.cream
        web.scrollView.backgroundColor = Self.cream
        web.allowsBackForwardNavigationGestures = false
        if #available(iOS 16.4, *) { web.isInspectable = false }
        view = web
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        web.load(URLRequest(url: Self.start))
    }

    /// URL.path drops a trailing slash ("/app/" -> "/app"); URLComponents keeps it.
    static func pathOf(_ url: URL) -> String { URLComponents(url: url, resolvingAgainstBaseURL: false)?.path ?? url.path }

    // MARK: links: app pages stay inside, everything else opens in Safari, WhatsApp or Mail
    private func openOutside(_ url: URL) {
        var target = url
        if url.scheme == "app" { target = URL(string: Self.site + Self.pathOf(url) + (url.query.map { "?" + $0 } ?? "") + (url.fragment.map { "#" + $0 } ?? "")) ?? url }
        UIApplication.shared.open(target, options: [:], completionHandler: nil)
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.cancel) }
        let path = Self.pathOf(url)
        if url.scheme == "app" && (path == "/app" || path.hasPrefix("/app/") || path.hasPrefix("/assets/")) { return decisionHandler(.allow) }
        if url.scheme == "about" || url.scheme == "blob" || url.scheme == "data" { return decisionHandler(.allow) }
        openOutside(url)
        decisionHandler(.cancel)
    }

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url { openOutside(url) }
        return nil
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        // Quick health check written to the device log (used by the automated simulator test).
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.2) {
            webView.evaluateJavaScript("(window.ClearlyDueNative&&document.documentElement.classList.contains('native-ios')?'native ':'web ')+(document.querySelector('#su-name')?'signup':document.querySelector('.app-bottom,.app-tabs,.rows,.empty')?'app':'blank')") { v, _ in
                NSLog("CD_SMOKE %@", String(describing: v ?? "nil"))
            }
        }
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.reload() }

    // MARK: bridge
    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let m = message.body as? [String: Any], let a = m["a"] as? String else { return }
        switch a {
        case "save":
            guard let b = m["b"] as? String, let data = Data(base64Encoded: b, options: .ignoreUnknownCharacters) else { return }
            share(data: data, name: (m["n"] as? String) ?? "ClearlyDue")
        case "print":
            let pc = UIPrintInteractionController.shared
            let info = UIPrintInfo(dictionary: nil)
            info.jobName = "ClearlyDue"
            info.outputType = .general
            pc.printInfo = info
            pc.printFormatter = web.viewPrintFormatter()
            pc.present(animated: true, completionHandler: nil)
        case "open":
            if let s = m["u"] as? String, let url = URL(string: s) { openOutside(url) }
        default: break
        }
    }

    private func share(data: Data, name: String) {
        let clean = name.components(separatedBy: CharacterSet(charactersIn: "/\\:*?\"<>|")).joined(separator: "-")
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent("shared", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let file = dir.appendingPathComponent(clean.isEmpty ? "ClearlyDue" : clean)
        do { try data.write(to: file, options: .atomic) } catch { return }
        let sheet = UIActivityViewController(activityItems: [file], applicationActivities: nil)
        if let pop = sheet.popoverPresentationController {
            pop.sourceView = view
            pop.sourceRect = CGRect(x: view.bounds.midX, y: view.bounds.midY, width: 1, height: 1)
            pop.permittedArrowDirections = []
        }
        present(sheet, animated: true)
    }
}

/// Avoids a retain cycle between WKUserContentController and the view controller.
final class WeakHandler: NSObject, WKScriptMessageHandler {
    weak var target: WKScriptMessageHandler?
    init(_ target: WKScriptMessageHandler) { self.target = target }
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { target?.userContentController(c, didReceive: m) }
}

/// Serves the bundled web app (the "web" folder in the app bundle) for app://clearlydue/...
final class BundleSchemeHandler: NSObject, WKURLSchemeHandler {
    private let root = Bundle.main.url(forResource: "web", withExtension: nil)!
    private static let mime: [String: String] = [
        "html": "text/html", "js": "text/javascript", "css": "text/css", "json": "application/json",
        "webmanifest": "application/manifest+json", "svg": "image/svg+xml", "png": "image/png",
        "woff": "font/woff", "woff2": "font/woff2", "txt": "text/plain"
    ]

    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else { return task.didFailWithError(URLError(.badURL)) }
        var path = WebViewController.pathOf(url)
        if path.isEmpty || path.hasSuffix("/") { path += "index.html" }
        var file = root.appendingPathComponent(String(path.drop(while: { $0 == "/" }))).standardizedFileURL
        var isDir: ObjCBool = false
        if FileManager.default.fileExists(atPath: file.path, isDirectory: &isDir), isDir.boolValue { file = file.appendingPathComponent("index.html") }
        guard file.path.hasPrefix(root.standardizedFileURL.path), let data = try? Data(contentsOf: file) else {
            let r = HTTPURLResponse(url: url, statusCode: 404, httpVersion: "HTTP/1.1", headerFields: ["Content-Type": "text/plain"])!
            task.didReceive(r); task.didReceive(Data()); task.didFinish(); return
        }
        let type = Self.mime[file.pathExtension.lowercased()] ?? "application/octet-stream"
        let headers = ["Content-Type": type.hasPrefix("text/") || type.hasSuffix("json") || type.hasSuffix("javascript") ? type + "; charset=utf-8" : type,
                       "Content-Length": String(data.count), "Cache-Control": "no-cache"]
        let r = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!
        task.didReceive(r)
        task.didReceive(data)
        task.didFinish()
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}
}
