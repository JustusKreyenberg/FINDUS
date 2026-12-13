package de.findus.scan

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.nfc.NfcAdapter
import android.nfc.Tag
import android.nfc.tech.NfcV
import android.os.Build
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.View
import android.view.WindowInsets
import android.webkit.CookieManager
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.*

/**
 * FINDUS (Android) – zeigt die FINDUS-Weboberfläche in der App und liefert jeden
 * Chip-Scan direkt an die gerade offene Seite.
 *
 * Übergabe an FINDUS: Die App setzt den Seitenanker auf  #chip-<UID>-<Zähler>.
 * FINDUS entscheidet selbst, was der Scan in der aktuellen Ansicht bedeutet
 * (beim Buchen: Werkzeug abhaken, beim Initialisieren: UID eintragen, sonst: Werkzeugpass).
 *
 * Bewusst ohne Bibliotheken: nur Android-SDK + Kotlin.
 */
class MainActivity : Activity(), NfcAdapter.ReaderCallback {

    private val NAVY = Color.parseColor("#000F30")
    private val ORANGE = Color.parseColor("#FF6000")
    // Beim Bauen festgelegt (GitHub-Variable FINDUS_URL), siehe app/build.gradle.kts
    private val STANDARD_URL = BuildConfig.STANDARD_URL

    private var nfc: NfcAdapter? = null
    private lateinit var web: WebView
    private lateinit var info: TextView
    private var lastUid: String? = null
    private var zaehler = 0

    private val prefs by lazy { getSharedPreferences("findus", MODE_PRIVATE) }
    private val basis get() = prefs.getString("base", STANDARD_URL)!!.substringBefore("#")

    private var geladen = false
    private var wartend: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        nfc = NfcAdapter.getDefaultAdapter(this)
        @Suppress("DEPRECATION") window.statusBarColor = NAVY
        setContentView(buildUi())
        web.loadUrl(basis)
        when {
            nfc == null -> info.text = "Kein NFC"
            !nfc!!.isEnabled -> info.text = "NFC ist aus"
        }
        handleIntent(intent)
    }

    override fun onResume() {
        super.onResume()
        // Solange die App vorne ist, liest sie jeden Chip direkt (kein Android-Auswahldialog).
        nfc?.enableReaderMode(
            this, this,
            NfcAdapter.FLAG_READER_NFC_V or NfcAdapter.FLAG_READER_NFC_A or
                NfcAdapter.FLAG_READER_SKIP_NDEF_CHECK,
            null
        )
    }

    override fun onPause() {
        super.onPause()
        nfc?.disableReaderMode(this)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (web.canGoBack()) web.goBack() else @Suppress("DEPRECATION") super.onBackPressed()
    }

    /** App wurde durch Antippen eines Chips gestartet. */
    private fun handleIntent(i: Intent?) {
        if (i?.action != NfcAdapter.ACTION_TECH_DISCOVERED) return
        val tag: Tag? = if (Build.VERSION.SDK_INT >= 33)
            i.getParcelableExtra(NfcAdapter.EXTRA_TAG, Tag::class.java)
        else @Suppress("DEPRECATION") i.getParcelableExtra<Tag>(NfcAdapter.EXTRA_TAG)
        tag?.let { onTagDiscovered(it) }
    }

    /** Wird im Hintergrund-Thread aufgerufen, sobald ein Chip erkannt wird. */
    override fun onTagDiscovered(tag: Tag) {
        val isV = tag.techList.contains(NfcV::class.java.name)
        // Android liefert die ISO-15693-UID rückwärts (E0 zuletzt) – gedreht passt sie zu NFC Tools und Zoller.
        val bytes = if (isV) tag.id.reversedArray() else tag.id
        val uid = bytes.joinToString(":") { "%02X".format(it.toInt() and 0xFF) }
        runOnUiThread {
            if (!isV) { toast("Kein ISO-15693-Chip: $uid"); return@runOnUiThread }
            lastUid = uid
            info.text = "Chip …" + uid.takeLast(5)
            web.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY)
            anFindus(uid)
        }
    }

    /** Scan an die offene FINDUS-Seite geben (oder FINDUS mit dem Scan neu laden). */
    private fun anFindus(uid: String) {
        val anker = "chip-" + uid.replace(":", "") + "-" + (++zaehler)
        // Seite lädt noch (z. B. App gerade durch den Chip gestartet): merken und nach dem Laden übergeben.
        if (!geladen) { wartend = anker; return }
        val url = web.url ?: ""
        if (url.startsWith(basis)) {
            web.evaluateJavascript("location.hash='$anker'", null)
        } else {
            web.loadUrl("$basis#$anker")
        }
    }

    private fun inChrome() {
        val url = basis + (lastUid?.let { "#chip-" + it.replace(":", "") } ?: "")
        val view = Intent(Intent.ACTION_VIEW, Uri.parse(url))
        try { startActivity(Intent(view).setPackage("com.android.chrome")) } catch (e: Exception) {
            try { startActivity(view) } catch (e2: Exception) { toast("Kein Browser gefunden") }
        }
    }

    private fun einstellungen() {
        val feld = EditText(this).apply {
            setText(basis); inputType = InputType.TYPE_TEXT_VARIATION_URI; textSize = 14f
        }
        AlertDialog.Builder(this)
            .setTitle("Adresse von FINDUS")
            .setMessage("Später die Adresse des eigenen Servers eintragen.")
            .setView(feld)
            .setPositiveButton("Speichern") { _, _ ->
                val u = feld.text.toString().trim()
                if (!adresseErlaubt(u))
                    toast("Nur https:// – oder http:// mit privater Adresse (192.168.…, 10.…)")
                else { prefs.edit().putString("base", u).apply(); web.loadUrl(basis) }
            }
            .setNeutralButton("UID kopieren") { _, _ -> kopieren() }
            .setNegativeButton("Abbrechen", null)
            .show()
    }

    private fun kopieren() {
        val uid = lastUid ?: return toast("Noch kein Chip gescannt")
        (getSystemService(CLIPBOARD_SERVICE) as ClipboardManager)
            .setPrimaryClip(ClipData.newPlainText("Chip-UID", uid))
        toast("UID kopiert: $uid")
    }

    private fun toast(t: String) = Toast.makeText(this, t, Toast.LENGTH_SHORT).show()

    // ------------------------------------------------------------------ Oberfläche
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    @SuppressLint("SetJavaScriptEnabled")
    private fun buildUi(): View {
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(NAVY) }
        // Android 15 zeichnet bis unter die Statusleiste: Platz dafür freihalten.
        root.setOnApplyWindowInsetsListener { v, ins ->
            val (oben, unten) = if (Build.VERSION.SDK_INT >= 30)
                ins.getInsets(WindowInsets.Type.systemBars()).let { it.top to it.bottom }
            else @Suppress("DEPRECATION") (ins.systemWindowInsetTop to ins.systemWindowInsetBottom)
            v.setPadding(0, oben, 0, unten); ins
        }

        // Kopfleiste: Logo, Name, letzter Chip, Chrome, Einstellungen
        val kopf = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
            setBackgroundColor(NAVY); setPadding(dp(12), 0, dp(4), 0)
        }
        // Schmale Leiste: Logo und Titel zeigt die FINDUS-Seite selbst.
        info = TextView(this).apply {
            text = "bereit zum Scannen"; textSize = 12f; setTextColor(Color.parseColor("#C9D1E6"))
            setPadding(0, 0, dp(6), 0); gravity = Gravity.START
        }
        kopf.addView(info, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        fun knopf(t: String, f: () -> Unit) = Button(this).apply {
            text = t; textSize = 12f; setTextColor(Color.WHITE); isAllCaps = false
            backgroundTintList = ColorStateList.valueOf(Color.parseColor("#1E2A4C")); setOnClickListener { f() }
            minWidth = 0; minimumWidth = 0; minHeight = 0; minimumHeight = 0; setPadding(dp(10), 0, dp(10), 0)
        }
        if (basis.startsWith("https://claude.ai/"))
            kopf.addView(knopf("Chrome") { inChrome() }, LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, dp(28)))
        kopf.addView(knopf("⚙") { einstellungen() }, LinearLayout.LayoutParams(dp(36), dp(28)))
        root.addView(kopf)

        // FINDUS-Weboberfläche
        web = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            webViewClient = object : WebViewClient() {
                // Prototyp auf claude.ai: Nach der Anmeldung landet man auf der Claude-Startseite –
                // dann direkt zurück zu FINDUS. (Auf dem eigenen Server nicht nötig.)
                override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                    geladen = false
                }
                override fun onPageFinished(view: WebView, url: String) {
                    geladen = true
                    if (url.startsWith(basis)) wartend?.let {
                        wartend = null
                        view.evaluateJavascript("location.hash='$it'", null)
                    }
                    val u = Uri.parse(url)
                    if (basis.startsWith("https://claude.ai/") && u.host == "claude.ai" &&
                        !url.startsWith(basis) && (u.path ?: "/") in setOf("", "/", "/new", "/recents", "/projects")
                    ) view.loadUrl(basis)
                }
            }
        }
        CookieManager.getInstance().apply { setAcceptCookie(true); setAcceptThirdPartyCookies(web, true) }
        root.addView(web, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f))
        return root
    }

    /** https immer; http nur im privaten Netz (Heim-WLAN, Emulator). */
    private fun adresseErlaubt(u: String): Boolean {
        if (u.startsWith("https://")) return true
        if (!u.startsWith("http://")) return false
        val host = Uri.parse(u).host ?: return false
        if (host == "localhost") return true
        val t = host.split(".").mapNotNull { it.toIntOrNull() }
        if (t.size != 4) return false
        return t[0] == 10 || (t[0] == 192 && t[1] == 168) || (t[0] == 172 && t[1] in 16..31)
    }
}
