package com.lorenzocruciani.jack;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;

import androidx.core.content.FileProvider;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Arrays;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Aggiorna l'app con un tocco: scarica l'APK nuovo (solo dal rilascio di Jack su GitHub, l'indirizzo e'
 * scritto qui e la pagina non lo puo' cambiare), controlla che sia Jack con la stessa firma e lo passa
 * all'installatore di Android, che chiede solo «Aggiorna». Chat, accesso e impostazioni restano.
 *
 * Cambia l'icona di Jack nella schermata Home. Ogni icona e' un "activity-alias" nel
 * manifest (vedi mobile/prepara_android.py): se ne tiene acceso uno solo.
 * Il cambio si applica quando si esce dall'app, cosi' il launcher non la chiude mentre la usi.
 */
@CapacitorPlugin(name = "IconaApp")
public class IconaAppPlugin extends Plugin {
    private static final String PREF = "jack_icona";
    private static final String DA_APPLICARE = "da_applicare";
    private static final String ATTUALE = "attuale";
    private static final String BARRE = "barre";

    // Impronta delle icone con cui e' stata compilata quest'app (la scrive mobile/prepara_android.py):
    // il sito la confronta con la sua e, se il logo e' cambiato, propone l'app nuova.
    private static final String VERSIONE_ICONE = "sviluppo";
    // Il commit da cui e' compilata (anche questa la scrive prepara_android.py): il sito la confronta con
    // quella pubblicata e, se ce n'e' una piu' nuova, propone «Aggiorna».
    private static final String VERSIONE_APP = "sviluppo";
    // «jack» se firmata con la chiave fissa di Jack (si aggiorna sopra), «prova» se con quella che cambia ogni volta.
    private static final String FIRMA_APP = "prova";
    private static final String APK =
            "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-android/Jack.apk";

    /** Le barre del telefono (in alto con l'ora, in basso quella dei gesti) del colore dello sfondo di Jack. Lo dice la
     *  pagina a ogni cambio di tema (static/aspetto.js); si ricorda per la prossima apertura, cosi' sono giuste subito. */
    @PluginMethod
    public void barre(PluginCall call) {
        final boolean scuro = Boolean.TRUE.equals(call.getBoolean("scuro", false));
        final String colore = call.getString("colore", "");
        if (colore == null || !colore.matches("#[0-9a-fA-F]{6}")) {
            call.reject("Colore non valido.");
            return;
        }
        getContext().getSharedPreferences(PREF, Context.MODE_PRIVATE).edit()
            .putString(BARRE, (scuro ? "1" : "0") + colore).apply();
        final android.app.Activity attivita = getActivity();
        if (attivita != null) attivita.runOnUiThread(() -> colora(attivita, scuro, colore));
        call.resolve();
    }

    /** All'avvio, prima che la pagina arrivi: i colori dell'ultima volta (la prima volta, il tema del telefono). */
    static void coloraDaMemoria(android.app.Activity attivita) {
        String v = attivita.getSharedPreferences(PREF, Context.MODE_PRIVATE).getString(BARRE, "");
        if (v != null && v.matches("[01]#[0-9a-fA-F]{6}")) {
            colora(attivita, v.charAt(0) == '1', v.substring(1));
            return;
        }
        int notte = attivita.getResources().getConfiguration().uiMode & android.content.res.Configuration.UI_MODE_NIGHT_MASK;
        boolean scuro = notte == android.content.res.Configuration.UI_MODE_NIGHT_YES;
        colora(attivita, scuro, scuro ? "#1a1a19" : "#fdfdfc");
    }

    private static void colora(android.app.Activity attivita, boolean scuro, String colore) {
        try {
            android.view.Window w = attivita.getWindow();
            int c = android.graphics.Color.parseColor(colore);
            w.setStatusBarColor(c);
            w.setNavigationBarColor(c);
            if (Build.VERSION.SDK_INT >= 29) w.setNavigationBarContrastEnforced(false);
            w.getDecorView().setBackgroundColor(c);
            // Le scritte e la barra dei gesti: chiare sullo scuro, scure sul chiaro.
            androidx.core.view.WindowInsetsControllerCompat segni =
                androidx.core.view.WindowCompat.getInsetsController(w, w.getDecorView());
            segni.setAppearanceLightStatusBars(!scuro);
            segni.setAppearanceLightNavigationBars(!scuro);
        } catch (Exception e) { /* restano i colori del telefono */ }
    }

    /** L'indirizzo di questo telefono per le notifiche di Jack (Firebase): la pagina lo manda al server. */
    @PluginMethod
    public void tokenNotifiche(PluginCall call) {
        try {
            com.google.firebase.messaging.FirebaseMessaging.getInstance().getToken().addOnCompleteListener(t -> {
                if (t.isSuccessful() && t.getResult() != null) {
                    JSObject r = new JSObject();
                    r.put("token", t.getResult());
                    call.resolve(r);
                } else {
                    call.reject("Notifiche non disponibili su questo telefono.");
                }
            });
        } catch (Exception e) { // app compilata senza google-services.json: niente notifiche ad app chiusa
            call.reject("Notifiche non configurate in questa app.");
        }
    }

    /** Android 14+: la chiamata di Jack a schermo intero serve un permesso che l'utente da' nelle impostazioni.
     *  {serve: true} se manca; con apri=true porta alla pagina giusta delle impostazioni. */
    @PluginMethod
    public void permessoChiamate(PluginCall call) {
        JSObject r = new JSObject();
        boolean serve = false;
        if (Build.VERSION.SDK_INT >= 34) {
            android.app.NotificationManager nm =
                (android.app.NotificationManager) getContext().getSystemService(Context.NOTIFICATION_SERVICE);
            serve = nm != null && !nm.canUseFullScreenIntent();
            if (serve && Boolean.TRUE.equals(call.getBoolean("apri", false))) {
                try {
                    Intent i = new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT,
                        Uri.parse("package:" + getContext().getPackageName()));
                    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    getContext().startActivity(i);
                } catch (Exception e) { /* telefono senza quella pagina: resta la notifica che squilla */ }
            }
        }
        r.put("serve", serve);
        // Xiaomi, Redmi, POCO: per mostrare la chiamata col telefono bloccato serve un loro permesso in piu'
        // («Mostra sulla schermata di blocco»), spento di base. La pagina lo spiega e apre la schermata giusta.
        String marca = Build.MANUFACTURER == null ? "" : Build.MANUFACTURER.toLowerCase(java.util.Locale.ROOT);
        r.put("marca", marca);
        if ("blocco".equals(call.getString("pagina", ""))) {
            String pacchetto = getContext().getPackageName();
            Intent miui = new Intent("miui.intent.action.APP_PERM_EDITOR")
                .setClassName("com.miui.securitycenter", "com.miui.permcenter.permissions.PermissionsEditorActivity")
                .putExtra("extra_pkgname", pacchetto)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            try {
                getContext().startActivity(miui);
            } catch (Exception e) {
                try {  // le impostazioni dell'app, su ogni telefono
                    getContext().startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + pacchetto)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (Exception ignorata) { /* niente pagina: resta la notifica che squilla */ }
            }
        }
        call.resolve(r);
    }

    @PluginMethod
    public void versione(PluginCall call) {
        JSObject r = new JSObject();
        r.put("icone", VERSIONE_ICONE);
        r.put("app", VERSIONE_APP);
        r.put("firma", FIRMA_APP);
        call.resolve(r);
    }

    // ---- Salvare e condividere una foto o un video della chat (static/visore.js): il browser dentro l'app non sa farlo.
    // La pagina dice «percorso» (/media/..., preso qui dal server di Jack col tuo accesso) oppure «dati» (il file in base64,
    // per quello che sta solo su questo telefono). Mai un indirizzo di un altro sito.

    @PluginMethod
    public void salvaMedia(PluginCall call) {
        inDisparte(call, () -> {
            File f = prendiMedia(call);
            try {
                String tipo = tipoDi(f.getName());
                boolean video = tipo.startsWith("video/");
                if (!video && !tipo.startsWith("image/")) throw new Exception("Non e' una foto ne' un video.");
                if (Build.VERSION.SDK_INT < 29) {  // Android vecchio: senza permessi in piu' si passa dal menu «Condividi»
                    condividi(f, tipo);
                    return false;
                }
                android.content.ContentValues v = new android.content.ContentValues();
                v.put(android.provider.MediaStore.MediaColumns.DISPLAY_NAME, "Jack-" + System.currentTimeMillis() + "-" + f.getName());
                v.put(android.provider.MediaStore.MediaColumns.MIME_TYPE, tipo);
                v.put(android.provider.MediaStore.MediaColumns.RELATIVE_PATH, video ? "Movies/Jack" : "Pictures/Jack");
                v.put(android.provider.MediaStore.MediaColumns.IS_PENDING, 1);
                android.content.ContentResolver galleria = getContext().getContentResolver();
                Uri dove = galleria.insert(video ? android.provider.MediaStore.Video.Media.getContentUri(android.provider.MediaStore.VOLUME_EXTERNAL_PRIMARY)
                        : android.provider.MediaStore.Images.Media.getContentUri(android.provider.MediaStore.VOLUME_EXTERNAL_PRIMARY), v);
                if (dove == null) throw new Exception("La galleria non risponde.");
                try (InputStream in = new java.io.FileInputStream(f); OutputStream out = galleria.openOutputStream(dove)) {
                    copia(in, out);
                } catch (Exception e) {
                    galleria.delete(dove, null, null);  // niente foto a meta' nella galleria
                    throw e;
                }
                v.clear();
                v.put(android.provider.MediaStore.MediaColumns.IS_PENDING, 0);
                galleria.update(dove, v, null, null);
                return true;
            } finally {
                if (Build.VERSION.SDK_INT >= 29) f.delete();
            }
        });
    }

    @PluginMethod
    public void condividiMedia(PluginCall call) {
        inDisparte(call, () -> {
            File f = prendiMedia(call);
            condividi(f, tipoDi(f.getName()));
            return false;
        });
    }

    /** true se il file e' finito davvero nella galleria: la pagina lo dice solo allora. */
    private interface Lavoro { boolean fai() throws Exception; }

    private static void inDisparte(PluginCall call, Lavoro lavoro) {
        new Thread(() -> {
            try {
                JSObject r = new JSObject();
                r.put("salvato", lavoro.fai());
                call.resolve(r);
            } catch (Throwable e) {  // anche la memoria finita: l'app non si chiude
                call.reject("Non riuscito.");
            }
        }).start();
    }

    private void condividi(File f, String tipo) {
        Uri uri = FileProvider.getUriForFile(getContext(), getContext().getPackageName() + ".fileprovider", f);
        Intent manda = new Intent(Intent.ACTION_SEND).setType(tipo).putExtra(Intent.EXTRA_STREAM, uri);
        manda.setClipData(android.content.ClipData.newRawUri("", uri));
        manda.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        Intent scelta = Intent.createChooser(manda, null);
        scelta.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        getContext().startActivity(scelta);
    }

    private static String tipoDi(String nome) {
        String est = nome.substring(nome.lastIndexOf('.') + 1).toLowerCase(java.util.Locale.ROOT);
        String tipo = android.webkit.MimeTypeMap.getSingleton().getMimeTypeFromExtension(est);
        return tipo != null && (tipo.startsWith("image/") || tipo.startsWith("video/") || tipo.equals("application/pdf")) ? tipo : "application/octet-stream";
    }

    private static long copia(InputStream in, OutputStream out) throws Exception {
        byte[] buf = new byte[1 << 16];
        int n;
        long totale = 0;
        while ((n = in.read(buf)) > 0) {
            out.write(buf, 0, n);
            totale += n;
            if (totale > 2200L * 1024 * 1024) throw new Exception("File troppo grande.");
        }
        return totale;
    }

    /** Il file, in una cartella di passaggio che si svuota da sola: quelli di piu' di un'ora fa se ne vanno. */
    private File prendiMedia(PluginCall call) throws Exception {
        File cartella = new File(getContext().getCacheDir(), "media-jack");
        cartella.mkdirs();
        File[] vecchi = cartella.listFiles();
        if (vecchi != null) for (File x : vecchi) if (x.lastModified() < System.currentTimeMillis() - 3600000L) x.delete();
        String percorso = call.getString("percorso", ""), dati = call.getString("dati", ""), nome = call.getString("nome", "");
        String est = "";
        if (percorso != null && !percorso.isEmpty()) {
            if (!percorso.matches("/media/[A-Za-z0-9._-]+")) throw new Exception("Indirizzo non valido.");
            est = estensione(percorso);
        }
        if (est.isEmpty()) est = estensione(nome);
        File f = File.createTempFile("foto", est.isEmpty() ? ".jpg" : "." + est, cartella);
        try (OutputStream out = new FileOutputStream(f)) {
            if (percorso != null && !percorso.isEmpty()) {
                scaricaMedia(percorso, out);
            } else {
                if (dati == null || dati.isEmpty()) throw new Exception("Niente da salvare.");
                out.write(android.util.Base64.decode(dati, android.util.Base64.DEFAULT));
            }
        } catch (Exception e) {
            f.delete();
            throw e;
        }
        return f;
    }

    private static String estensione(String nome) {
        String e = nome == null || nome.lastIndexOf('.') < 0 ? "" : nome.substring(nome.lastIndexOf('.') + 1).toLowerCase(java.util.Locale.ROOT);
        return e.matches("[a-z0-9]{2,5}") ? e : "";
    }

    private void scaricaMedia(String percorso, OutputStream out) throws Exception {
        String base = getBridge().getConfig().getServerUrl();
        if (base == null || !base.startsWith("https://")) throw new Exception("Indirizzo di Jack non valido.");
        while (base.endsWith("/")) base = base.substring(0, base.length() - 1);
        String indirizzo = base + percorso;
        for (int salti = 0; salti < 5; salti++) {
            HttpURLConnection c = (HttpURLConnection) new URL(indirizzo).openConnection();
            try {
                c.setInstanceFollowRedirects(false);
                c.setConnectTimeout(20000);
                c.setReadTimeout(60000);
                if (indirizzo.startsWith(base + "/")) {  // il tuo accesso va solo al server di Jack, mai all'archivio dei file
                    String biscotti = android.webkit.CookieManager.getInstance().getCookie(base);
                    if (biscotti != null) c.setRequestProperty("Cookie", biscotti);
                }
                int codice = c.getResponseCode();
                if (codice >= 300 && codice < 400) {
                    String dove = c.getHeaderField("Location");
                    if (dove == null || !dove.startsWith("https://")) throw new Exception("Indirizzo non valido.");
                    indirizzo = dove;
                    continue;
                }
                if (codice != 200) throw new Exception("File non disponibile (" + codice + ").");
                try (InputStream in = c.getInputStream()) { copia(in, out); }
                return;
            } finally {
                c.disconnect();
            }
        }
        throw new Exception("Troppi rinvii.");
    }

    @PluginMethod
    public void aggiorna(PluginCall call) {
        Context ctx = getContext();
        if (Build.VERSION.SDK_INT >= 26 && !ctx.getPackageManager().canRequestPackageInstalls()) {
            // La prima volta Android vuole il permesso di installare aggiornamenti da Jack.
            Intent permesso = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                    Uri.parse("package:" + ctx.getPackageName()));
            permesso.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            ctx.startActivity(permesso);
            JSObject r = new JSObject();
            r.put("stato", "permesso");
            call.resolve(r);
            return;
        }
        new Thread(() -> {
            try {
                File cartella = new File(ctx.getCacheDir(), "aggiornamento");
                cartella.mkdirs();
                File apk = new File(cartella, "Jack.apk");
                scarica(apk);
                controlla(ctx, apk);
                Uri uri = FileProvider.getUriForFile(ctx, ctx.getPackageName() + ".aggiornamento", apk);
                Intent installa = new Intent(Intent.ACTION_VIEW);
                installa.setDataAndType(uri, "application/vnd.android.package-archive");
                installa.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(installa);
                JSObject r = new JSObject();
                r.put("stato", "installa");
                call.resolve(r);
            } catch (Exception e) {
                call.reject(e.getMessage() != null ? e.getMessage() : "Non sono riuscito a scaricare Jack nuovo.");
            }
        }).start();
    }

    private static void scarica(File destinazione) throws Exception {
        String indirizzo = APK;
        HttpURLConnection c = null;
        // GitHub manda a un altro indirizzo per il file vero: si seguono i rinvii (solo https).
        for (int salti = 0; salti < 5; salti++) {
            c = (HttpURLConnection) new URL(indirizzo).openConnection();
            c.setInstanceFollowRedirects(false);
            c.setConnectTimeout(20000);
            c.setReadTimeout(60000);
            int codice = c.getResponseCode();
            if (codice >= 300 && codice < 400) {
                String dove = c.getHeaderField("Location");
                c.disconnect();
                if (dove == null || !dove.startsWith("https://")) throw new Exception("Indirizzo dell'aggiornamento non valido.");
                indirizzo = dove;
                continue;
            }
            if (codice != 200) throw new Exception("Aggiornamento non disponibile adesso (" + codice + ").");
            break;
        }
        try (InputStream in = c.getInputStream(); OutputStream out = new FileOutputStream(destinazione)) {
            byte[] buf = new byte[1 << 16];
            int n;
            long totale = 0;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
                totale += n;
                if (totale > 200L * 1024 * 1024) throw new Exception("File troppo grande.");
            }
        } finally {
            c.disconnect();
        }
    }

    @SuppressWarnings("deprecation")
    private static void controlla(Context ctx, File apk) throws Exception {
        PackageManager pm = ctx.getPackageManager();
        int flag = Build.VERSION.SDK_INT >= 28 ? PackageManager.GET_SIGNING_CERTIFICATES : PackageManager.GET_SIGNATURES;
        PackageInfo nuovo = pm.getPackageArchiveInfo(apk.getPath(), flag);
        if (nuovo == null || !ctx.getPackageName().equals(nuovo.packageName)) throw new Exception("Il file scaricato non è Jack.");
        PackageInfo mio = pm.getPackageInfo(ctx.getPackageName(), flag);
        Signature[] a = firme(mio);
        Signature[] b = firme(nuovo);
        if (a != null && b != null && b.length > 0 && !Arrays.equals(a, b)) {
            throw new Exception("Quest'app ha la firma vecchia: disinstallala e installa Jack nuovo da jack-ai-eu.onrender.com/scarica (solo questa volta).");
        }
    }

    @SuppressWarnings("deprecation")
    private static Signature[] firme(PackageInfo p) {
        if (Build.VERSION.SDK_INT >= 28 && p.signingInfo != null) return p.signingInfo.getApkContentsSigners();
        return p.signatures;
    }

    private SharedPreferences prefs() {
        return getContext().getSharedPreferences(PREF, Context.MODE_PRIVATE);
    }

    @PluginMethod
    public void imposta(PluginCall call) {
        String id = call.getString("id", "atomo");
        if (!id.matches("[a-z]{3,30}") || !esiste(id)) id = "atomo";
        prefs().edit().putString(DA_APPLICARE, id).apply();
        JSObject r = new JSObject();
        r.put("id", id);
        call.resolve(r);
    }

    @PluginMethod
    public void attuale(PluginCall call) {
        JSObject r = new JSObject();
        r.put("id", prefs().getString(ATTUALE, "atomo"));
        call.resolve(r);
    }

    @Override
    protected void handleOnStop() {
        super.handleOnStop();
        String nuova = prefs().getString(DA_APPLICARE, null);
        String vecchia = prefs().getString(ATTUALE, "atomo");
        if (nuova == null || nuova.equals(vecchia)) return;
        PackageManager pm = getContext().getPackageManager();
        try {
            pm.setComponentEnabledSetting(alias(nuova), PackageManager.COMPONENT_ENABLED_STATE_ENABLED, PackageManager.DONT_KILL_APP);
            pm.setComponentEnabledSetting(alias(vecchia), PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
            prefs().edit().putString(ATTUALE, nuova).remove(DA_APPLICARE).apply();
        } catch (Exception e) {
            // alias mancante: resta l'icona attuale
        }
    }

    private boolean esiste(String id) {
        try {
            getContext().getPackageManager().getActivityInfo(alias(id), PackageManager.MATCH_DISABLED_COMPONENTS);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private ComponentName alias(String id) {
        return new ComponentName(getContext().getPackageName(), getContext().getPackageName() + ".Icona_" + id);
    }
}
