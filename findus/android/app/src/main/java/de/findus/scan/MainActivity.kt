package de.findus.scan

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.app.PendingIntent
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.content.pm.PackageInstaller
import android.content.pm.PackageManager
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.nfc.NfcAdapter
import android.nfc.Tag
import android.nfc.tech.NfcV
import android.os.Build
import android.os.Bundle
import android.provider.MediaStore
import android.text.InputType
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.View
import android.view.WindowInsets
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.*
import androidx.core.content.FileProvider
import com.google.zxing.integration.android.IntentIntegrator
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/**
 * FINDUS (Android) – zeigt die FINDUS-Weboberfläche in der App und liefert jeden
 * Chip-Scan direkt an die gerade offene Seite.
 *
 * Übergabe an FINDUS: Die App setzt den Seitenanker auf  #chip-<UID>-<Zähler>.
 * FINDUS entscheidet selbst, was der Scan in der aktuellen Ansicht bedeutet
 * (beim Buchen: Werkzeug abhaken, beim Initialisieren: UID eintragen, sonst: Werkzeugpass).
 *
 * App-Update: Beim Start fragt die App den FINDUS-Server nach /app/version.json. Gibt es dort eine
 * neuere (mit demselben Schlüssel signierte) Version, bietet sie das Update an; Android fragt vor
 * der Installation selbst nach.
 *
 * Kamera für Rüstfotos: <input type="file" capture> der Seite öffnet direkt die Kamera. Das Foto liegt nur im
 * Cache der App (nicht in der Galerie, Kundenteile!), die Seite verkleinert es und schickt es an den Server.
 *
 * QR-Codes (Rüstkiste, Fach, Maschine, Vorrichtung): Die Seite ruft FindusApp.qr() auf, die App scannt mit der
 * Kamera (ZXing, läuft ohne Internet und ohne Google-Dienste) und gibt den Text an window.findusQr(text).
 *
 * Bibliotheken: nur ZXing (QR) und androidx.core (FileProvider für die Kamera), sonst Android-SDK + Kotlin.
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

    private val ACTION_INSTALL = "de.findus.scan.INSTALL_STATUS"
    private var geladen = false
    private var wartend: String? = null
    private var wartendQr: String? = null

    // Rüstfotos über die Kamera
    private val REQ_KAMERA = 41
    private val REQ_DATEI = 42
    private val REQ_RECHT_KAMERA = 43
    private var dateiRueckgabe: ValueCallback<Array<Uri>>? = null
    private var fotoUri: Uri? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        nfc = NfcAdapter.getDefaultAdapter(this)
        @Suppress("DEPRECATION") window.statusBarColor = NAVY
        setContentView(buildUi())
        alteFotosLoeschen()
        web.loadUrl(basis)
        when {
            nfc == null -> info.text = "Kein NFC"
            !nfc!!.isEnabled -> info.text = "NFC ist aus"
        }
        handleIntent(intent)
        if (intent?.action != ACTION_INSTALL) updatePruefen(meldenWennAktuell = false)
    }

    override fun onResume() {
        super.onResume()
        MeldeDienst.appVorne = true
        meldeDienstAbgleichen()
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
        MeldeDienst.appVorne = false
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
        if (i?.action == ACTION_INSTALL) { installStatus(i); return }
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
        val melden = CheckBox(this).apply {
            text = "Meldung bei neuer Ersatzanforderung, auch wenn die App zu ist (nur Werkzeugraum; zeigt dauerhaft eine kleine Meldung)"
            textSize = 13f; isChecked = prefs.getBoolean("melden", false)
        }
        val inhalt = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(4), dp(20), 0)
            addView(feld)
            addView(TextView(context).apply {
                text = "App-Version ${BuildConfig.VERSION_NAME} – Nach Update suchen"
                textSize = 13f; setTextColor(ORANGE); setPadding(0, dp(12), 0, dp(4))
                setOnClickListener { updatePruefen(meldenWennAktuell = true) }
            })
            addView(melden)
        }
        AlertDialog.Builder(this)
            .setTitle("Adresse von FINDUS")
            .setMessage("Später die Adresse des eigenen Servers eintragen.")
            .setView(inhalt)
            .setPositiveButton("Speichern") { _, _ ->
                val u = feld.text.toString().trim()
                if (!adresseErlaubt(u))
                    toast("Nur https:// – oder http:// mit privater Adresse (192.168.…, 10.…)")
                else {
                    prefs.edit().putString("base", u).putBoolean("melden", melden.isChecked).apply()
                    web.loadUrl(basis)
                    if (melden.isChecked && Build.VERSION.SDK_INT >= 33 &&
                        checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                        requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), REQ_RECHT_MELDEN)
                    meldeDienstAbgleichen()
                }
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

    // ------------------------------------------------------------------ App-Update
    /** Adresse des FINDUS-Servers (ohne Pfad) – nicht beim Prototyp auf claude.ai. */
    private fun serverWurzel(): String? = serverWurzelVon(basis)

    // ------------------------------------------------------------------ Hintergrund-Meldung (Ersatzanforderungen)
    private val REQ_RECHT_MELDEN = 44

    /** Startet oder stoppt den Meldedienst je nach Einstellung (⚙) und Serveradresse. */
    private fun meldeDienstAbgleichen() {
        val i = Intent(this, MeldeDienst::class.java)
        try {
            if (prefs.getBoolean("melden", false) && serverWurzel() != null) startForegroundService(i) else stopService(i)
        } catch (e: Exception) {
            toast("Hintergrund-Meldung konnte nicht gestartet werden")
        }
    }

    companion object {
        /** Adresse des FINDUS-Servers (ohne Pfad); null beim Prototyp auf claude.ai oder bei ungültiger Adresse. */
        fun serverWurzelVon(basis: String): String? {
            val u = Uri.parse(basis.substringBefore("#"))
            if (u.host == null || u.host == "claude.ai" || !adresseErlaubt(basis)) return null
            return "${u.scheme}://${u.encodedAuthority}"
        }

        fun adresseErlaubt(u: String): Boolean {
            if (u.startsWith("https://")) return true
            if (!u.startsWith("http://")) return false
            val host = Uri.parse(u).host ?: return false
            if (host == "localhost") return true
            val t = host.split(".").mapNotNull { it.toIntOrNull() }
            if (t.size != 4) return false
            return t[0] == 10 || (t[0] == 192 && t[1] == 168) || (t[0] == 172 && t[1] in 16..31)
        }
    }

    /** Fragt den Server nach einer neueren App und bietet das Update an. */
    private fun updatePruefen(meldenWennAktuell: Boolean) {
        val wurzel = serverWurzel()
        if (wurzel == null) {
            if (meldenWennAktuell) toast("Updates gibt es nur vom eigenen FINDUS-Server")
            return
        }
        Thread {
            val info = try {
                val c = URL("$wurzel/app/version.json").openConnection() as HttpURLConnection
                c.connectTimeout = 5000; c.readTimeout = 5000
                try {
                    if (c.responseCode == 200) JSONObject(c.inputStream.bufferedReader().readText()) else null
                } finally { c.disconnect() }
            } catch (e: Exception) { null }
            runOnUiThread {
                if (isFinishing) return@runOnUiThread
                val code = info?.optInt("versionCode") ?: 0
                if (info == null || code <= BuildConfig.VERSION_CODE) {
                    if (meldenWennAktuell)
                        toast(if (info == null) "Keine App auf dem Server" else "App ist aktuell (${BuildConfig.VERSION_NAME})")
                    return@runOnUiThread
                }
                val name = info.optString("versionName", code.toString())
                AlertDialog.Builder(this)
                    .setTitle("Neue FINDUS-App")
                    .setMessage("Version $name ist verfügbar (installiert: ${BuildConfig.VERSION_NAME}).\nJetzt aktualisieren?")
                    .setPositiveButton("Aktualisieren") { _, _ -> updateLaden(wurzel, info.optString("sha256")) }
                    .setNegativeButton("Später", null)
                    .show()
            }
        }.start()
    }

    /** Lädt die APK direkt in eine Installations-Sitzung, prüft die Prüfsumme und übergibt an Android. */
    private fun updateLaden(wurzel: String, sha: String) {
        toast("App wird geladen …")
        Thread {
            val installer = packageManager.packageInstaller
            var id = -1
            val fehler = try {
                id = installer.createSession(PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL))
                installer.openSession(id).use { s ->
                    val md = MessageDigest.getInstance("SHA-256")
                    val c = URL("$wurzel/app/findus.apk").openConnection() as HttpURLConnection
                    c.connectTimeout = 5000; c.readTimeout = 30000
                    try {
                        if (c.responseCode != 200) throw IllegalStateException("Server antwortet ${c.responseCode}")
                        s.openWrite("findus.apk", 0, -1).use { out ->
                            c.inputStream.use { inp ->
                                val buf = ByteArray(64 * 1024)
                                while (true) {
                                    val n = inp.read(buf)
                                    if (n < 0) break
                                    md.update(buf, 0, n); out.write(buf, 0, n)
                                }
                            }
                            s.fsync(out)
                        }
                    } finally { c.disconnect() }
                    val ist = md.digest().joinToString("") { "%02x".format(it) }
                    if (!ist.equals(sha, ignoreCase = true)) throw IllegalStateException("Prüfsumme passt nicht")
                    val ziel = Intent(this, MainActivity::class.java).setAction(ACTION_INSTALL)
                    val flags = PendingIntent.FLAG_UPDATE_CURRENT or
                        (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0)
                    s.commit(PendingIntent.getActivity(this, 1, ziel, flags).intentSender)
                }
                null
            } catch (e: Exception) {
                if (id >= 0) try { installer.abandonSession(id) } catch (_: Exception) {}
                e.message ?: e.javaClass.simpleName
            }
            if (fehler != null) runOnUiThread { toast("Update fehlgeschlagen: $fehler") }
        }.start()
    }

    /** Rückmeldung von Android zur Installation. */
    private fun installStatus(i: Intent) {
        when (i.getIntExtra(PackageInstaller.EXTRA_STATUS, -999)) {
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                val bestaetigen: Intent? = if (Build.VERSION.SDK_INT >= 33)
                    i.getParcelableExtra(Intent.EXTRA_INTENT, Intent::class.java)
                else @Suppress("DEPRECATION") i.getParcelableExtra(Intent.EXTRA_INTENT)
                bestaetigen?.let { startActivity(it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
            }
            PackageInstaller.STATUS_SUCCESS -> toast("App aktualisiert")
            else -> toast("Update nicht installiert: " +
                (i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE) ?: "abgebrochen"))
        }
    }

    // ------------------------------------------------------------------ Kamera (Rüstfotos) und QR
    /** Von der Seite aufgerufen: window.FindusApp.qr() */
    inner class Bruecke {
        @JavascriptInterface fun qr() { runOnUiThread { qrScannen() } }
        @JavascriptInterface fun version(): String = BuildConfig.VERSION_NAME
    }

    private fun qrScannen() {
        IntentIntegrator(this)
            .setDesiredBarcodeFormats(IntentIntegrator.QR_CODE)
            .setPrompt("QR-Code von Rüstkiste, Fach, Maschine oder Vorrichtung")
            .setBeepEnabled(false)
            .setOrientationLocked(false)
            .initiateScan()
    }

    /** Gescannten Text an die Seite geben (als JSON-String, damit nichts als Code ausgeführt wird). */
    private fun qrAnFindus(text: String) {
        if (!geladen) { wartendQr = text; return }
        web.evaluateJavascript("window.findusQr&&window.findusQr(${JSONObject.quote(text)})", null)
    }

    private fun kameraStarten() {
        if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.CAMERA), REQ_RECHT_KAMERA)
            return
        }
        try {
            val ordner = File(cacheDir, "fotos").apply { mkdirs() }
            val datei = File(ordner, "foto_${System.currentTimeMillis()}.jpg")
            val uri = FileProvider.getUriForFile(this, "$packageName.dateien", datei)
            fotoUri = uri
            val i = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
                .putExtra(MediaStore.EXTRA_OUTPUT, uri)
                .addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            @Suppress("DEPRECATION") startActivityForResult(i, REQ_KAMERA)
        } catch (e: Exception) {
            toast("Kamera nicht verfügbar: ${e.message ?: e.javaClass.simpleName}")
            dateiZurueck(null)
        }
    }

    private fun dateiZurueck(uris: Array<Uri>?) {
        dateiRueckgabe?.onReceiveValue(uris)
        dateiRueckgabe = null
    }

    /** Fotos im Cache älter als einen Tag löschen (die Seite hat sie längst an den Server geschickt). */
    private fun alteFotosLoeschen() {
        val grenze = System.currentTimeMillis() - 24 * 3600 * 1000L
        File(cacheDir, "fotos").listFiles()?.forEach { if (it.lastModified() < grenze) it.delete() }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode != REQ_RECHT_KAMERA) return
        if (grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED) kameraStarten()
        else { toast("Ohne Kamera-Erlaubnis keine Fotos"); dateiZurueck(null) }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        when (requestCode) {
            REQ_KAMERA -> dateiZurueck(if (resultCode == RESULT_OK) fotoUri?.let { arrayOf(it) } else null)
            REQ_DATEI -> dateiZurueck(WebChromeClient.FileChooserParams.parseResult(resultCode, data))
            else -> {
                val r = IntentIntegrator.parseActivityResult(requestCode, resultCode, data)
                if (r != null) {
                    r.contents?.let { qrAnFindus(it) }
                    return
                }
                @Suppress("DEPRECATION") super.onActivityResult(requestCode, resultCode, data)
            }
        }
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
                    wartendQr?.let { wartendQr = null; qrAnFindus(it) }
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
        web.addJavascriptInterface(Bruecke(), "FindusApp")
        web.webChromeClient = object : WebChromeClient() {
            // <input type="file"> der Seite: mit capture direkt die Kamera, sonst Galerie/Dateien
            override fun onShowFileChooser(view: WebView, cb: ValueCallback<Array<Uri>>, p: FileChooserParams): Boolean {
                dateiRueckgabe?.onReceiveValue(null)
                dateiRueckgabe = cb
                val bild = p.acceptTypes.any { it.startsWith("image") }
                if (bild && p.isCaptureEnabled) { kameraStarten(); return true }
                return try {
                    @Suppress("DEPRECATION") startActivityForResult(p.createIntent(), REQ_DATEI); true
                } catch (e: Exception) { dateiRueckgabe = null; false }
            }
        }
        CookieManager.getInstance().apply { setAcceptCookie(true); setAcceptThirdPartyCookies(web, true) }
        root.addView(web, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f))
        return root
    }

    /** https immer; http nur im privaten Netz (Heim-WLAN, Emulator). */
}
