package de.findus.scan

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.webkit.CookieManager
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/**
 * Hintergrund-Abfrage für neue Ersatzanforderungen (Werkzeugraum), ohne Google-Dienste.
 *
 * Fragt alle 20 Sekunden `/api/ersatz/offen` am eigenen FINDUS-Server ab (mit der Anmeldung der
 * App, die im WebView gespeichert ist) und meldet jede neue Anforderung einmal als Benachrichtigung.
 * Läuft als Vordergrunddienst mit dauerhafter Meldung; einschalten unter ⚙ in der App.
 * Ist die App vorne, zeigt die Seite selbst das Banner – dann gibt es keine zweite Meldung.
 */
class MeldeDienst : Service() {

    companion object {
        @Volatile var appVorne = false
        const val KANAL_DIENST = "findus_dienst"
        const val KANAL_ERSATZ = "findus_ersatz"
        private const val INTERVALL_MS = 20_000L
        private const val INTERVALL_FEHLER_MS = 60_000L
    }

    @Volatile private var laeuft = false
    private var faden: Thread? = null
    private val prefs by lazy { getSharedPreferences("findus", MODE_PRIVATE) }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        kanaeleAnlegen()
        val n = Notification.Builder(this, KANAL_DIENST)
            .setSmallIcon(android.R.drawable.stat_notify_sync_noanim)
            .setContentTitle("FINDUS")
            .setContentText("Wartet auf Ersatzanforderungen")
            .setContentIntent(oeffnen())
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 34) startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        else startForeground(1, n)
        if (!laeuft) {
            laeuft = true
            faden = Thread { schleife() }.also { it.isDaemon = true; it.start() }
        }
        return START_STICKY
    }

    override fun onDestroy() {
        laeuft = false
        faden?.interrupt()
        super.onDestroy()
    }

    private fun kanaeleAnlegen() {
        val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        nm.createNotificationChannel(NotificationChannel(KANAL_DIENST, "FINDUS läuft im Hintergrund", NotificationManager.IMPORTANCE_MIN))
        nm.createNotificationChannel(NotificationChannel(KANAL_ERSATZ, "Ersatzanforderungen", NotificationManager.IMPORTANCE_HIGH))
    }

    private fun oeffnen(): PendingIntent = PendingIntent.getActivity(
        this, 0, Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_NEW_TASK),
        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
    )

    private fun schleife() {
        while (laeuft) {
            var pause = INTERVALL_MS
            try {
                abfragen()
            } catch (e: InterruptedException) {
                return
            } catch (e: Exception) {
                pause = INTERVALL_FEHLER_MS      // kein Netz, nicht angemeldet, Server aus: seltener versuchen
            }
            try { Thread.sleep(pause) } catch (e: InterruptedException) { return }
        }
    }

    /** Fragt die offenen Anforderungen ab und meldet die, die noch nicht gemeldet wurden. */
    private fun abfragen() {
        val wurzel = MainActivity.serverWurzelVon(prefs.getString("base", BuildConfig.STANDARD_URL)!!) ?: throw IllegalStateException("kein Server")
        val c = URL("$wurzel/api/ersatz/offen").openConnection() as HttpURLConnection
        try {
            c.connectTimeout = 8000; c.readTimeout = 8000
            CookieManager.getInstance().getCookie(wurzel)?.let { c.setRequestProperty("Cookie", it) }
            if (c.responseCode != 200) throw IllegalStateException("HTTP ${c.responseCode}")
            val offen = JSONObject(c.inputStream.bufferedReader().readText()).getJSONArray("offen")
            val jetzt = HashSet<String>()
            val gemeldet = prefs.getStringSet("ersatz_gemeldet", emptySet())!!.toHashSet()
            for (i in 0 until offen.length()) {
                val a = offen.getJSONObject(i)
                val id = a.getString("id")
                jetzt.add(id)
                if (id !in gemeldet && !appVorne) melden(id, a.optString("text"), a.optBoolean("steht"))
            }
            // Gemeldet bleibt nur, was noch offen ist; wer erledigt ist, fällt heraus (neue Anforderung = neue Nummer).
            val neu = HashSet<String>(jetzt.filter { it in gemeldet || !appVorne })
            if (appVorne) neu.addAll(jetzt)
            prefs.edit().putStringSet("ersatz_gemeldet", neu).apply()
        } finally {
            c.disconnect()
        }
    }

    private fun melden(id: String, text: String, steht: Boolean) {
        val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        val n = Notification.Builder(this, KANAL_ERSATZ)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle(if (steht) "Ersatz: MASCHINE STEHT" else "Ersatz angefordert")
            .setContentText(text)
            .setStyle(Notification.BigTextStyle().bigText(text))
            .setContentIntent(oeffnen())
            .setAutoCancel(true)
            .build()
        nm.notify(10 + (id.filter { it.isDigit() }.toIntOrNull() ?: id.hashCode().and(0xFFFF)), n)
    }
}
