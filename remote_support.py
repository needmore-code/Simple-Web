from flask import Flask, render_template_string
import webbrowser

app = Flask(__name__)

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Remote Support</title>
    <style>
        * { box-sizing: border-box; }
        body {
            display: grid;
            min-height: 100vh;
            margin: 0;
            padding: 24px;
            place-items: center;
            color: #17323a;
            background: linear-gradient(145deg, #b9f1e8, #e5fbf6 55%, #c9e8f4);
            font-family: Arial, Helvetica, sans-serif;
        }
        main {
            width: min(680px, 100%);
            padding: 36px;
            border-radius: 20px;
            background: rgba(255, 255, 255, .94);
            box-shadow: 0 16px 45px rgba(24, 76, 82, .13);
        }
        h1 { margin-top: 0; }
        p, li { color: #526a70; line-height: 1.6; }
        .actions { display: grid; gap: 14px; margin: 26px 0; }
        .action {
            padding: 18px;
            border: 1px solid #d5ebe7;
            border-radius: 12px;
            background: #f7fcfa;
        }
        .action h2 { margin: 0 0 8px; font-size: 19px; }
        .action p { margin: 0 0 14px; }
        a {
            display: inline-block;
            padding: 11px 15px;
            border-radius: 8px;
            color: white;
            background: #087c78;
            font-weight: 700;
            text-decoration: none;
        }
        a:hover { background: #06635f; }
        .notice {
            padding: 14px 16px;
            border-left: 4px solid #168d85;
            border-radius: 6px;
            background: #eef9f5;
        }
        @media (max-width: 520px) {
            main { padding: 26px 20px; }
        }
    </style>
</head>
<body>
    <main>
        <h1>Remote Support</h1>
        <p>Start a support session with Windows Quick Assist. Both people need to be present:
        the helper provides a temporary code, and the person receiving help approves the session
        on their device before screen sharing or control begins.</p>

        <section class="actions" aria-label="Choose your role">
            <article class="action">
                <h2>I need help</h2>
                <p>Open Quick Assist, enter the code from your trusted helper, and review the
                on-screen request. Choose <strong>Allow</strong> only if you agree to the session.</p>
                <a href="ms-quick-assist:">Open Quick Assist</a>
            </article>
            <article class="action">
                <h2>I'm helping someone</h2>
                <p>Open Quick Assist, choose the option to help another person, then share its
                temporary security code with them. They must approve access on their device.</p>
                <a href="ms-quick-assist:">Open Quick Assist</a>
            </article>
        </section>

        <p class="notice"><strong>Safety:</strong> This launcher does not connect to an IP address,
        discover devices, or bypass approval. Quick Assist requires a temporary code and approval
        from the person receiving help. Never share a code with someone you do not trust.</p>
    </main>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML_PAGE)


if __name__ == "__main__":
    webbrowser.open("http://127.0.0.1:5003")
    app.run(host="127.0.0.1", port=5003, debug=False)
