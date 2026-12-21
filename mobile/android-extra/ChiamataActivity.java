package com.lorenzocruciani.jack;

import android.app.Activity;
import android.app.AlarmManager;
import android.app.KeyguardManager;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.view.animation.AccelerateDecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.lang.ref.WeakReference;

/**
 * «Jack ti chiama» a schermo intero, anche col telefono bloccato e lo schermo spento: si accende da sola, come una
 * chiamata vera (JackMessaggi la apre dalla notifica). Mostra solo chi chiama e i due tasti, mai le chat: per
 * questo e' un'attivita' a parte e non Jack (che sopra il blocco schermo non si apre, per la privacy).
 * Rispondi: smette di squillare, si sblocca il telefono (impronta, volto o PIN) e Jack parla. Rifiuta: il messaggio
 * resta come notifica. Suoneria e vibrazione vengono dalla notifica (canale «Jack ti chiama»): seguono la modalita'
 * del telefono, suono o solo vibrazione.
 */
public class ChiamataActivity extends Activity {
    static final String CODICE = "codice";
    private static WeakReference<ChiamataActivity> aperta = new WeakReference<>(null);
    private final Handler tempo = new Handler(Looper.getMainLooper());
    private String codice = "";
    private TextView sotto;
    private View comandi;
    private View cerchio;
    private boolean risposto = false;

    /** La chiamata e' finita altrove (rifiutata dalla notifica, persa, risposta da Jack): lo schermo si chiude. */
    static void chiudiSeAperta() {
        ChiamataActivity a = aperta.get();
        if (a != null) a.runOnUiThread(a::finish);
    }

    @Override
    protected void onCreate(Bundle stato) {
        super.onCreate(stato);
        aperta = new WeakReference<>(this);
        sopraIlBlocco();
        String c = getIntent().getStringExtra(CODICE);
        codice = c == null ? "" : c;
        setContentView(schermo());
        // Un minuto senza risposta: chiamata persa (la notifica la chiude ChiamataRifiuta, qui solo lo schermo).
        tempo.postDelayed(this::finish, 60000);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        String c = intent.getStringExtra(CODICE);
        if (c != null) codice = c;
    }

    @Override
    protected void onDestroy() {
        tempo.removeCallbacksAndMessages(null);
        if (aperta.get() == this) aperta = new WeakReference<>(null);
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        // Indietro non chiude la chiamata: come al telefono, si sceglie Rispondi o Rifiuta.
    }

    private void sopraIlBlocco() {
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 27) {
            setShowWhenLocked(true);
            setTurnScreenOn(true);
        } else {
            w.addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        }
        w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 21) {
            w.setStatusBarColor(Color.TRANSPARENT);
            w.setNavigationBarColor(Color.parseColor("#101012"));
            w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
        }
    }

    private int dp(float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }

    private View schermo() {
        FrameLayout radice = new FrameLayout(this);
        GradientDrawable sfondo = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{Color.parseColor("#26262b"), Color.parseColor("#141416"), Color.parseColor("#101012")});
        radice.setBackground(sfondo);

        // In alto: foto di Jack con l'onda che pulsa, il nome e «ti sta chiamando…».
        LinearLayout alto = new LinearLayout(this);
        alto.setOrientation(LinearLayout.VERTICAL);
        alto.setGravity(Gravity.CENTER_HORIZONTAL);
        FrameLayout.LayoutParams pa = new FrameLayout.LayoutParams(-1, -2, Gravity.TOP);
        pa.topMargin = dp(110);
        radice.addView(alto, pa);

        FrameLayout foto = new FrameLayout(this);
        cerchio = new View(this);
        GradientDrawable onda = new GradientDrawable();
        onda.setShape(GradientDrawable.OVAL);
        onda.setColor(Color.argb(46, 255, 255, 255));
        cerchio.setBackground(onda);
        foto.addView(cerchio, new FrameLayout.LayoutParams(dp(120), dp(120), Gravity.CENTER));
        ImageView avatar = new ImageView(this);
        avatar.setImageResource(R.mipmap.ic_launcher);
        avatar.setScaleType(ImageView.ScaleType.CENTER_CROP);
        foto.addView(avatar, new FrameLayout.LayoutParams(dp(112), dp(112), Gravity.CENTER));
        alto.addView(foto, new LinearLayout.LayoutParams(dp(160), dp(160)));

        TextView nome = new TextView(this);
        nome.setText("Jack");
        nome.setTextColor(Color.WHITE);
        nome.setTextSize(TypedValue.COMPLEX_UNIT_SP, 34);
        nome.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        nome.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams pn = new LinearLayout.LayoutParams(-2, -2);
        pn.topMargin = dp(6);
        alto.addView(nome, pn);

        sotto = new TextView(this);
        sotto.setText("ti sta chiamando…");
        sotto.setTextColor(Color.parseColor("#a5a5aa"));
        sotto.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
        sotto.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams ps = new LinearLayout.LayoutParams(-2, -2);
        ps.topMargin = dp(6);
        alto.addView(sotto, ps);

        // In basso: Rifiuta (rosso, cornetta giu') e Rispondi (verde), come le chiamate del telefono.
        LinearLayout basso = new LinearLayout(this);
        basso.setOrientation(LinearLayout.HORIZONTAL);
        basso.setGravity(Gravity.CENTER);
        FrameLayout.LayoutParams pb = new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM);
        pb.bottomMargin = dp(72);
        radice.addView(basso, pb);
        basso.addView(tasto("Rifiuta", "#e0453a", true, v -> rifiuta()));
        View spazio = new View(this);
        basso.addView(spazio, new LinearLayout.LayoutParams(dp(96), 1));
        basso.addView(tasto("Rispondi", "#22a356", false, v -> rispondi()));
        comandi = basso;

        pulsa();
        return radice;
    }

    private View tasto(String testo, String colore, boolean giu, View.OnClickListener azione) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        ImageView b = new ImageView(this);
        GradientDrawable tondo = new GradientDrawable();
        tondo.setShape(GradientDrawable.OVAL);
        tondo.setColor(Color.parseColor(colore));
        b.setBackground(tondo);
        b.setImageResource(android.R.drawable.sym_action_call);
        b.setColorFilter(Color.WHITE);
        b.setScaleType(ImageView.ScaleType.CENTER_INSIDE);
        b.setPadding(dp(20), dp(20), dp(20), dp(20));
        if (giu) b.setRotation(135);
        b.setContentDescription(testo);
        b.setOnClickListener(azione);
        // Al tocco il tasto si stringe appena, come quelli veri.
        b.setOnTouchListener((v, e) -> {
            if (e.getAction() == android.view.MotionEvent.ACTION_DOWN) v.animate().scaleX(0.92f).scaleY(0.92f).setDuration(90).start();
            else if (e.getAction() == android.view.MotionEvent.ACTION_UP || e.getAction() == android.view.MotionEvent.ACTION_CANCEL) v.animate().scaleX(1f).scaleY(1f).setDuration(120).start();
            return false;
        });
        box.addView(b, new LinearLayout.LayoutParams(dp(74), dp(74)));
        TextView t = new TextView(this);
        t.setText(testo);
        t.setTextColor(Color.WHITE);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        t.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams pt = new LinearLayout.LayoutParams(-2, -2);
        pt.topMargin = dp(10);
        box.addView(t, pt);
        return box;
    }

    private void pulsa() {
        if (cerchio == null || risposto) return;
        cerchio.setScaleX(0.94f);
        cerchio.setScaleY(0.94f);
        cerchio.setAlpha(0.9f);
        cerchio.animate().scaleX(1.32f).scaleY(1.32f).alpha(0f).setDuration(1400)
                .setInterpolator(new AccelerateDecelerateInterpolator())
                .withEndAction(this::pulsa).start();
    }

    /** Smette di squillare e toglie la sveglia della chiamata persa. */
    private void zittisci() {
        ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).cancel(JackMessaggi.ID_CHIAMATA);
        PendingIntent persa = PendingIntent.getBroadcast(this, 4,
                new Intent(this, ChiamataRifiuta.class).setAction(ChiamataRifiuta.PERSA),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        AlarmManager sveglia = (AlarmManager) getSystemService(Context.ALARM_SERVICE);
        if (sveglia != null) sveglia.cancel(persa);
    }

    private void rifiuta() {
        tempo.removeCallbacksAndMessages(null);
        sendBroadcast(new Intent(this, ChiamataRifiuta.class).setAction(ChiamataRifiuta.RIFIUTA));
        finish();
    }

    private void rispondi() {
        if (!risposto) {
            risposto = true;
            tempo.removeCallbacksAndMessages(null);
            zittisci();
            cerchio.animate().cancel();
            cerchio.setAlpha(0f);
        }
        KeyguardManager km = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
        if (km != null && km.isKeyguardLocked() && Build.VERSION.SDK_INT >= 26) {
            // Prima si sblocca (Jack ha le tue chat): impronta, volto o PIN, poi Jack parla.
            sotto.setText("Sblocca il telefono per parlare con Jack");
            km.requestDismissKeyguard(this, new KeyguardManager.KeyguardDismissCallback() {
                @Override
                public void onDismissSucceeded() { apriJack(); }

                @Override
                public void onDismissCancelled() {
                    // Sblocco annullato: si resta qui, un tocco su Rispondi lo richiede.
                    sotto.setText("Tocca Rispondi e sblocca per parlare");
                }

                @Override
                public void onDismissError() { apriJack(); }
            });
            return;
        }
        if (Build.VERSION.SDK_INT < 26) getWindow().addFlags(WindowManager.LayoutParams.FLAG_DISMISS_KEYGUARD);
        apriJack();
    }

    private void apriJack() {
        comandi.setVisibility(View.INVISIBLE);
        sotto.setText("Collegamento…");
        String percorso = codice.matches("[0-9a-fA-F-]{36}") ? "/chat?chiamata=" + codice + "&risposto=1" : "/chat?risposto=1";
        startActivity(new Intent(this, MainActivity.class)
                .putExtra("jack_percorso", percorso)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP));
        finish();
        overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
    }
}
