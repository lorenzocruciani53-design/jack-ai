package com.lorenzocruciani.jack;

import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Cambia l'icona di Jack nella schermata Home. Ogni icona e' un "activity-alias" nel
 * manifest (vedi mobile/prepara_android.py): se ne tiene acceso uno solo.
 * Il cambio si applica quando si esce dall'app, cosi' il launcher non la chiude mentre la usi.
 */
@CapacitorPlugin(name = "IconaApp")
public class IconaAppPlugin extends Plugin {
    private static final String PREF = "jack_icona";
    private static final String DA_APPLICARE = "da_applicare";
    private static final String ATTUALE = "attuale";

    // Impronta delle icone con cui e' stata compilata quest'app (la scrive mobile/prepara_android.py):
    // il sito la confronta con la sua e, se il logo e' cambiato, propone l'app nuova.
    private static final String VERSIONE_ICONE = "sviluppo";

    @PluginMethod
    public void versione(PluginCall call) {
        JSObject r = new JSObject();
        r.put("icone", VERSIONE_ICONE);
        call.resolve(r);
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
