package com.lorenzocruciani.jack;

import android.app.NotificationManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.service.notification.StatusBarNotification;

/**
 * La chiamata di Jack finita senza risposta: «Rifiuta» toccato, oppure un minuto di squilli a vuoto (PERSA).
 * Smette di squillare e lascia il messaggio come notifica normale, cosi' sai comunque cosa c'era da fare.
 * Se intanto hai risposto (la chiamata non c'e' piu'), PERSA non fa niente.
 */
public class ChiamataRifiuta extends BroadcastReceiver {
    static final String RIFIUTA = "com.lorenzocruciani.jack.CHIAMATA_RIFIUTA";
    static final String PERSA = "com.lorenzocruciani.jack.CHIAMATA_PERSA";

    @Override
    public void onReceive(Context ctx, Intent intent) {
        NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        boolean persa = PERSA.equals(intent.getAction());
        if (persa && !squilla(nm)) return; // gia' risposto o rifiutato
        nm.cancel(JackMessaggi.ID_CHIAMATA);
        ChiamataActivity.chiudiSeAperta(); // rifiutata dalla notifica o persa: si chiude anche lo schermo
        String testo = ctx.getSharedPreferences(JackMessaggi.PREF, Context.MODE_PRIVATE).getString("chiamata_testo", "");
        if (testo == null) testo = "";
        JackMessaggi.avviso(ctx, persa ? "Chiamata persa da Jack" : "Jack",
                testo.isEmpty() ? "Ti ho chiamato: apri Jack per sentire cosa volevo dirti." : testo, "/chat");
    }

    private static boolean squilla(NotificationManager nm) {
        if (Build.VERSION.SDK_INT < 23) return true;
        for (StatusBarNotification n : nm.getActiveNotifications()) {
            if (n.getId() == JackMessaggi.ID_CHIAMATA) return true;
        }
        return false;
    }
}
