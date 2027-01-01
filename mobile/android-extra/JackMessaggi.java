package com.lorenzocruciani.jack;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;

import androidx.core.app.NotificationCompat;
import androidx.core.app.Person;

import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

import java.util.Map;
import java.util.regex.Pattern;

/**
 * Le notifiche di Jack anche ad app chiusa (Firebase): i promemoria e gli avvisi come notifiche normali,
 * «Jack ti chiama» come una chiamata vera (schermata a tutto schermo, suoneria, Rispondi / Rifiuta).
 * Il server manda solo dati (app/notifiche_app.py): la notifica la costruisce l'app, qui.
 * Rispondi apre Jack su /chat?chiamata=<codice>&risposto=1: Jack dice il messaggio a voce e poi si parla.
 */
public class JackMessaggi extends FirebaseMessagingService {
    // Canale nuovo (22/12/2026): le impostazioni di un canale non si cambiano piu' dopo averlo creato, e quello di
    // prima poteva essere rimasto senza vibrazione. Si riparte da questo, con suoneria e vibrazione da chiamata.
    static final String CANALE_CHIAMATE = "jack_chiamate_2";
    private static final String CANALE_VECCHIO = "jack_chiamate";
    static final String CANALE_AVVISI = "jack_avvisi";
    static final int ID_CHIAMATA = 4242;
    static final String PREF = "jack_notifiche";
    private static final Pattern CODICE = Pattern.compile("[0-9a-fA-F-]{36}");

    @Override
    public void onNewToken(String token) {
        // Il nuovo indirizzo di questo telefono: la pagina lo rimanda al server alla prossima apertura.
        getSharedPreferences(PREF, MODE_PRIVATE).edit().putString("token", token).apply();
    }

    private static String valore(Map<String, String> dati, String chiave, String altrimenti) {
        String v = dati.get(chiave);
        return v == null || v.isEmpty() ? altrimenti : v;
    }

    @Override
    public void onMessageReceived(RemoteMessage messaggio) {
        Map<String, String> dati = messaggio.getData();
        String corpo = valore(dati, "corpo", "");
        if ("chiamata".equals(dati.get("tipo"))) {
            chiamata(this, corpo, valore(dati, "codice", ""));
        } else {
            avviso(this, valore(dati, "titolo", "Jack"), corpo, valore(dati, "url", "/chat"));
        }
    }

    /** Apre Jack su un percorso del sito (solo percorsi di Jack: mai un altro sito). */
    static PendingIntent apri(Context ctx, String percorso, int codiceRichiesta) {
        if (percorso == null || !percorso.startsWith("/") || percorso.startsWith("//")) percorso = "/chat";
        Intent intent = new Intent(ctx, MainActivity.class)
                .putExtra("jack_percorso", percorso)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return PendingIntent.getActivity(ctx, codiceRichiesta, intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void canali(Context ctx) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = ctx.getSystemService(NotificationManager.class);
        if (nm.getNotificationChannel(CANALE_VECCHIO) != null) nm.deleteNotificationChannel(CANALE_VECCHIO);
        if (nm.getNotificationChannel(CANALE_CHIAMATE) == null) {
            NotificationChannel c = new NotificationChannel(CANALE_CHIAMATE, "Jack ti chiama", NotificationManager.IMPORTANCE_HIGH);
            c.setDescription("Le chiamate di Jack: sveglie e cose da non perdere.");
            Uri suoneria = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE);
            c.setSound(suoneria, new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_NOTIFICATION_RINGTONE)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
            // Vibra come una chiamata, anche col telefono in modalita' vibrazione (lo squillo continua: FLAG_INSISTENT).
            c.enableVibration(true);
            c.setVibrationPattern(VIBRAZIONE);
            c.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            nm.createNotificationChannel(c);
        }
        if (nm.getNotificationChannel(CANALE_AVVISI) == null) {
            NotificationChannel c = new NotificationChannel(CANALE_AVVISI, "Promemoria e avvisi", NotificationManager.IMPORTANCE_HIGH);
            c.setDescription("Promemoria, lavori finiti e avvisi di Jack.");
            nm.createNotificationChannel(c);
        }
    }

    private static final long[] VIBRAZIONE = {0, 1000, 800, 1000, 800};

    static void chiamata(Context ctx, String testo, String codice) {
        canali(ctx);
        String base = CODICE.matcher(codice).matches() ? "/chat?chiamata=" + codice : "/chat";
        // Lo schermo della chiamata (ChiamataActivity): si accende anche col telefono bloccato, senza mostrare le chat.
        PendingIntent schermo = PendingIntent.getActivity(ctx, 1,
                new Intent(ctx, ChiamataActivity.class)
                        .putExtra(ChiamataActivity.CODICE, CODICE.matcher(codice).matches() ? codice : "")
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_NO_USER_ACTION),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        PendingIntent rispondi = apri(ctx, base + (base.contains("?") ? "&" : "?") + "risposto=1", 2);
        // Il messaggio resta da parte: se rifiuti o non rispondi, arriva come notifica (cosa c'e' da fare).
        ctx.getSharedPreferences(PREF, MODE_PRIVATE).edit().putString("chiamata_testo", testo).apply();
        PendingIntent rifiuta = PendingIntent.getBroadcast(ctx, 3,
                new Intent(ctx, ChiamataRifiuta.class).setAction(ChiamataRifiuta.RIFIUTA),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        // Dopo un minuto senza risposta: chiamata persa (smette di squillare e lascia il messaggio).
        PendingIntent persa = PendingIntent.getBroadcast(ctx, 4,
                new Intent(ctx, ChiamataRifiuta.class).setAction(ChiamataRifiuta.PERSA),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        android.app.AlarmManager sveglia = (android.app.AlarmManager) ctx.getSystemService(Context.ALARM_SERVICE);
        if (sveglia != null) {
            long tra = System.currentTimeMillis() + 60000;
            if (Build.VERSION.SDK_INT >= 23) sveglia.setAndAllowWhileIdle(android.app.AlarmManager.RTC_WAKEUP, tra, persa);
            else sveglia.set(android.app.AlarmManager.RTC_WAKEUP, tra, persa);
        }
        // Il logo di Jack come foto di chi chiama, come in rubrica.
        Person jack = new Person.Builder().setName("Jack").setImportant(true)
                .setIcon(androidx.core.graphics.drawable.IconCompat.createWithResource(ctx, R.mipmap.jack_logo)).build();
        NotificationCompat.Builder b = new NotificationCompat.Builder(ctx, CANALE_CHIAMATE)
                .setSmallIcon(R.drawable.jack_notifica)
                .setColor(ctx.getResources().getColor(R.color.jack_accento))
                .setContentTitle("Jack ti sta chiamando")
                .setContentText("Chiamata in arrivo")  // come al telefono: il messaggio lo senti rispondendo
                .setCategory(NotificationCompat.CATEGORY_CALL)
                .setPriority(NotificationCompat.PRIORITY_MAX)
                .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
                .setContentIntent(schermo)
                .setFullScreenIntent(schermo, true)
                .setOngoing(true)
                .setTimeoutAfter(90000)  // riserva, se la sveglia del minuto non arriva
                .setStyle(NotificationCompat.CallStyle.forIncomingCall(jack, rifiuta, rispondi));
        if (Build.VERSION.SDK_INT < 26) {
            b.setSound(RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE));
            b.setVibrate(VIBRAZIONE);
        }
        Notification n = b.build();
        n.flags |= Notification.FLAG_INSISTENT; // la suoneria continua finche' non rispondi o rifiuti
        ((NotificationManager) ctx.getSystemService(NOTIFICATION_SERVICE)).notify(ID_CHIAMATA, n);
    }

    static void avviso(Context ctx, String titolo, String corpo, String url) {
        canali(ctx);
        int id = (int) (System.currentTimeMillis() % 100000) + 5000;
        Notification n = new NotificationCompat.Builder(ctx, CANALE_AVVISI)
                .setSmallIcon(R.drawable.jack_notifica)
                .setColor(ctx.getResources().getColor(R.color.jack_accento))
                .setContentTitle(titolo)
                .setContentText(corpo)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(corpo))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setAutoCancel(true)
                .setContentIntent(apri(ctx, url, id))
                .build();
        ((NotificationManager) ctx.getSystemService(NOTIFICATION_SERVICE)).notify(id, n);
    }
}
