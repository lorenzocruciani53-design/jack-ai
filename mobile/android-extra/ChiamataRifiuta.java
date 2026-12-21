package com.lorenzocruciani.jack;

import android.app.NotificationManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** «Rifiuta» sulla chiamata di Jack: smette di squillare (la chiamata resta tra i promemoria della chat). */
public class ChiamataRifiuta extends BroadcastReceiver {
    @Override
    public void onReceive(Context ctx, Intent intent) {
        ((NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE)).cancel(JackMessaggi.ID_CHIAMATA);
    }
}
