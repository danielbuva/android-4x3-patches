package org.android4x3.fieldsurvey;

import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.webkit.WebView;

/** Static, offline rendering fixture. JavaScript is disabled by default. */
public final class SurveyActivity extends Activity {
    @Override
    public void onCreate(Bundle savedState) {
        super.onCreate(savedState);
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        WebView scene = new WebView(this);
        scene.setBackgroundColor(0xff10161a);
        scene.getSettings().setBlockNetworkLoads(true);
        setContentView(scene);
        scene.loadUrl("file:///android_asset/scene.html");
    }
}
