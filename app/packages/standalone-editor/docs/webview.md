# Use it in a WebView or iframe

Load `dist/webview/index.html`. Your app and the page exchange JSON messages.

## Start-up

1. The page sends `loaded`.
2. You send `init` with your options.
3. The page sends `ready`. All other messages work from here on.

## Flutter

Uses [`webview_flutter`](https://pub.dev/packages/webview_flutter). Add the
HTML file to `assets/` and to `pubspec.yaml`.

```dart
late final WebViewController controller;

void send(Map<String, Object?> message) =>
    controller.runJavaScript('notesEditorReceive(${jsonEncode(message)})');

@override
void initState() {
  super.initState();
  controller = WebViewController()
    ..setJavaScriptMode(JavaScriptMode.unrestricted)
    // the channel must have this name
    ..addJavaScriptChannel('NotesEditorHost', onMessageReceived: (event) {
      final message = jsonDecode(event.message) as Map<String, dynamic>;
      switch (message['type']) {
        case 'loaded':
          send({'type': 'init', 'options': {'content': note.html, 'mobile': true}});
        case 'change':
          save(message['html'] as String);
      }
    })
    ..loadFlutterAsset('assets/editor.html');
}
```

## React Native

Uses [`react-native-webview`](https://github.com/react-native-webview/react-native-webview).

```tsx
const web = useRef<WebView>(null);
const send = (message: object) =>
  web.current?.injectJavaScript(
    `notesEditorReceive(${JSON.stringify(message)}); true;`
  );

<WebView
  ref={web}
  source={editorSource}
  originWhitelist={["*"]}
  onMessage={({ nativeEvent }) => {
    const message = JSON.parse(nativeEvent.data);
    if (message.type === "loaded")
      send({ type: "init", options: { content: note.html, mobile: true } });
    if (message.type === "change") save(message.html);
  }}
/>;
```

## iOS (WKWebView)

Add a script message handler named `NotesEditorHost`, and send messages with
`evaluateJavaScript("notesEditorReceive(\(json))")`.

## Iframe

Send with `frame.contentWindow.postMessage(message, origin)`. The editor accepts
messages only from the page that embeds it. See `examples/iframe.html`.

## Messages you send

| Message | Effect |
| --- | --- |
| `{type: "init", options?}` | Creates the editor. [Options](api.md#options) without the callbacks, plus `changeDelay` (default 300 ms). |
| `{type: "update", options}` | Changes options that are not fixed. |
| `{type: "setContent", html}` | Opens another document. Pending edits are sent first. |
| `{type: "setTheme", theme}` | `"light"`, `"dark"` or a theme object. |
| `{type: "setEditable", editable}` | Turns editing on or off. |
| `{type: "focus", position?}`, `{type: "blur"}` | Moves focus. |
| `{type: "run", command, args?, id?}` | Runs a [command](commands.md). With `id`, you get a `response`. |
| `{type: "get", id, what}` | Reads `html`, `json`, `text`, `stats`, `headings` or `selection`. Answered by `response`. |
| `{type: "insertAttachments", attachments}` | Adds images or files. |
| `{type: "updateAttachment", hash, changes}` | Updates one, such as its progress. |
| `{type: "resolve", id, result}` | Answers a `request`. |

## Messages you receive

| Message | Meaning |
| --- | --- |
| `loaded`, `ready` | See start-up. |
| `change {html, stats}` | The text changed. Sent after a pause, on blur, and when the page is hidden. |
| `selection {selection}` | The cursor moved. `selection.active` lists active formats, for building your own toolbar. |
| `focus`, `blur` | Focus changed. |
| `response {id, result}` | Answer to `get` or `run`. |
| `request {id, method, params}` | The editor needs something. **Always answer with `resolve`**, even with no result. |
| `openLink {url}` | A link was tapped. Check the address before opening it. |
| `pickAttachment {kind}` | Show a file picker: `image`, `file` or `camera`. |
| `downloadAttachment`, `previewAttachment {attachment}` | The user asked for one of these. |
| `copy {text, html}`, `downloadCsv {csv}` | Put this on the clipboard, or save it. |
| `featureLocked {feature}` | The user tried a locked feature. |
| `error {id?, message}` | A message of yours failed. |

Requests are `getAttachmentData` with `{hash, type}`, answered by a `data:` URL,
and `createInternalLink` with `{current?}`, answered by `{href, title}`.

## Advice

- **Save before closing.** Send `get` for `html` and wait for the answer before
  you remove the WebView, or edits from the last 300 ms can be lost.
- **Block navigation** to anything but the editor file, and handle `openLink`.
