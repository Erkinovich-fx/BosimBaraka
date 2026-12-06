import UIKit
import WebKit

/// Bosim Baraka — iOS ilova. Serverdagi mobil interfeysni (/app/) WKWebView ichida ochadi
/// va telefon imkoniyatlarini beradi: kamera/galereya (input type=file), qo'ng'iroq, ulashish,
/// tebranish, Telegram/Payme/Click ilovalarini ochish, tortib yangilash, internet yo'qligida xabar.
final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {

    static let server = (Bundle.main.object(forInfoDictionaryKey: "BBServerURL") as? String) ?? "https://bosimbaraka.uz"
    static let payHosts = ["checkout.paycom.uz", "test.paycom.uz", "payme.uz", "my.click.uz", "click.uz"]
    static let ourPaths = ["/app", "/api", "/assets", "/uploads", "/pay", "/oferta", "/privacy", "/support", "/delete-account"]

    private var web: WKWebView!
    private let green = UIColor(red: 0x15 / 255, green: 0x45 / 255, blue: 0x2B / 255, alpha: 1)
    private let cream = UIColor(red: 0xF4 / 255, green: 0xF3 / 255, blue: 0xEA / 255, alpha: 1)
    private var errorView: UIView?

    override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = green

        let cfg = WKWebViewConfiguration()
        cfg.allowsInlineMediaPlayback = true
        cfg.mediaTypesRequiringUserActionForPlayback = []          // yuklanishdagi "baa" ovozi
        cfg.websiteDataStore = .default()
        let ucc = WKUserContentController()
        ucc.add(self, name: "bosim")
        // sahifa bilan ko'prik: window.BosimIOS.share(...), openExternal(...), haptic()
        let bridge = """
        window.BosimIOS = {
          share: function(t, u) { webkit.messageHandlers.bosim.postMessage({a: 'share', text: t, url: u}); },
          openExternal: function(u) { webkit.messageHandlers.bosim.postMessage({a: 'open', url: u}); },
          haptic: function() { webkit.messageHandlers.bosim.postMessage({a: 'haptic'}); }
        };
        """
        ucc.addUserScript(WKUserScript(source: bridge, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        cfg.userContentController = ucc
        web = WKWebView(frame: .zero, configuration: cfg)
        // Brauzerga o'xshamaydigan User-Agent: bepul ngrok'ning ogohlantirish sahifasi chiqmasligi uchun (Android'dagidek)
        let ver = (Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String) ?? "1.0"
        web.customUserAgent = "BosimBarakaApp/\(ver) (iOS \(UIDevice.current.systemVersion); WebView)"
        web.navigationDelegate = self
        web.uiDelegate = self
        web.allowsBackForwardNavigationGestures = true
        web.backgroundColor = cream
        web.isOpaque = false
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.scrollView.bounces = true
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        NSLayoutConstraint.activate([
            web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            web.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor),
            web.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            web.trailingAnchor.constraint(equalTo: view.trailingAnchor),
        ])
        let refresh = UIRefreshControl()
        refresh.addTarget(self, action: #selector(onRefresh(_:)), for: .valueChanged)
        web.scrollView.refreshControl = refresh

        loadApp()
    }

    private func loadApp() {
        errorView?.removeFromSuperview(); errorView = nil
        if let url = URL(string: Self.server + "/app/") {
            web.load(URLRequest(url: url, cachePolicy: .useProtocolCachePolicy, timeoutInterval: 30))
        }
    }

    @objc private func onRefresh(_ sender: UIRefreshControl) {
        web.reload()
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { sender.endRefreshing() }
    }

    private func isOurs(_ url: URL) -> Bool {
        guard let s = URL(string: Self.server), url.host?.lowercased() == s.host?.lowercased() else { return false }
        return Self.ourPaths.contains { url.path.hasPrefix($0) }
    }

    private func isPay(_ url: URL) -> Bool {
        guard let h = url.host?.lowercased() else { return false }
        return Self.payHosts.contains { h == $0 || h.hasSuffix("." + $0) }
    }

    // MARK: navigatsiya
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.allow) }
        let scheme = url.scheme?.lowercased() ?? ""
        if scheme == "about" || scheme == "blob" || scheme == "data" { return decisionHandler(.allow) }
        if scheme != "http" && scheme != "https" {                     // tel:, tg:, payme:, mailto: ...
            UIApplication.shared.open(url)
            return decisionHandler(.cancel)
        }
        if isOurs(url) || isPay(url) || action.targetFrame?.isMainFrame == false {
            return decisionHandler(.allow)
        }
        UIApplication.shared.open(url)                                  // boshqa saytlar — Safari'da
        decisionHandler(.cancel)
    }

    /// target=_blank havolalar
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url {
            if isOurs(url) || isPay(url) { webView.load(URLRequest(url: url)) } else { UIApplication.shared.open(url) }
        }
        return nil
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) { showError(error) }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) { showError(error) }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let a = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(a, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let a = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "Bekor qilish", style: .cancel) { _ in completionHandler(false) })
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        present(a, animated: true)
    }

    private func showError(_ error: Error) {
        let ns = error as NSError
        if ns.code == NSURLErrorCancelled { return }
        errorView?.removeFromSuperview()
        let v = UIView(frame: view.bounds)
        v.backgroundColor = cream
        v.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        let stack = UIStackView()
        stack.axis = .vertical; stack.alignment = .center; stack.spacing = 12
        stack.translatesAutoresizingMaskIntoConstraints = false
        let icon = UILabel(); icon.text = "📡"; icon.font = .systemFont(ofSize: 60)
        let title = UILabel(); title.text = "Internet bilan aloqa yo'q"; title.font = .boldSystemFont(ofSize: 21); title.textColor = green
        let sub = UILabel(); sub.text = "Ulanishni tekshirib, qayta urinib ko'ring."; sub.textColor = .secondaryLabel; sub.numberOfLines = 0; sub.textAlignment = .center
        let btn = UIButton(type: .system)
        btn.setTitle("  Qayta urinish  ", for: .normal)
        btn.titleLabel?.font = .boldSystemFont(ofSize: 17)
        btn.backgroundColor = UIColor(red: 1, green: 0xC6 / 255, blue: 0x29 / 255, alpha: 1)
        btn.setTitleColor(green, for: .normal)
        btn.layer.cornerRadius = 14
        btn.contentEdgeInsets = UIEdgeInsets(top: 14, left: 28, bottom: 14, right: 28)
        btn.addTarget(self, action: #selector(retry), for: .touchUpInside)
        [icon, title, sub, btn].forEach(stack.addArrangedSubview)
        v.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerXAnchor.constraint(equalTo: v.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: v.centerYAnchor),
            stack.leadingAnchor.constraint(greaterThanOrEqualTo: v.leadingAnchor, constant: 24),
        ])
        view.addSubview(v)
        errorView = v
    }

    @objc private func retry() { loadApp() }

    // MARK: JS ko'prik
    func userContentController(_ ucc: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let body = message.body as? [String: Any], let action = body["a"] as? String else { return }
        switch action {
        case "share":
            let text = (body["text"] as? String) ?? ""
            var items: [Any] = [text]
            if let u = body["url"] as? String, let url = URL(string: u) { items.append(url) }
            let vc = UIActivityViewController(activityItems: items, applicationActivities: nil)
            vc.popoverPresentationController?.sourceView = view
            present(vc, animated: true)
        case "open":
            if let u = body["url"] as? String, let url = URL(string: u) { UIApplication.shared.open(url) }
        case "haptic":
            UIImpactFeedbackGenerator(style: .light).impactOccurred()
        default: break
        }
    }
}
