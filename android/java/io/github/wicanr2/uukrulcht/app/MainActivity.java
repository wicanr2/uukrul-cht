// SPDX-License-Identifier: LicenseRef-RRSAL-1.0
package io.github.wicanr2.uukrulcht.app;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Insets;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.widget.FrameLayout;

import java.util.Locale;

import go.Seq;
import io.github.wicanr2.uukrulcht.mobile.EbitenView;
import io.github.wicanr2.uukrulcht.mobile.Mobile;

/** Android 外殼（docs/spec/016）。資源與遊戲都在 Go 端，這裡只轉送生命週期與返回鍵。 */
public class MainActivity extends Activity {
    private EbitenView view;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        // 要先交出 Context，Ebitengine 才讀得到螢幕密度；少了這步畫面全黑。
        Seq.setContext(getApplicationContext());
        view = new EbitenView(this);
        setContentView(safeFrame(view));
        Mobile.start(getFilesDir().getAbsolutePath(), Locale.getDefault().toLanguageTag());
    }

    /** 避開手勢列與瀏海，內縮的地方留黑。API 30 起要自己處理，不處理時手勢列會蓋住下緣的按鈕。 */
    private View safeFrame(View game) {
        FrameLayout frame = new FrameLayout(this);
        frame.setBackgroundColor(Color.BLACK);
        frame.addView(game, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            frame.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
                @Override
                public WindowInsets onApplyWindowInsets(View v, WindowInsets insets) {
                    Insets edge = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                    v.setPadding(edge.left, edge.top, edge.right, edge.bottom);
                    return insets;
                }
            });
        }
        return frame;
    }

    /**
     * 觸控直接交給遊戲，不經過 EbitenView：它只回報更新當下按著的手指，
     * 更新慢的時候，很快的一下會漏掉。
     */
    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {
        int[] corner = new int[2];
        view.getLocationInWindow(corner);
        float density = getResources().getDisplayMetrics().density;
        int action = event.getActionMasked();
        boolean one = action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_POINTER_UP;
        for (int i = 0; i < event.getPointerCount(); i++) {
            if (one && i != event.getActionIndex()) {
                continue;
            }
            Mobile.touch(event.getPointerId(i), !one && action != MotionEvent.ACTION_CANCEL,
                    (event.getX(i) - corner[0]) / density, (event.getY(i) - corner[1]) / density);
        }
        return true;
    }

    /** 返回鍵交給遊戲當 Esc。EbitenView 會吃掉所有按鍵，所以在分派前攔下。 */
    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        if (event.getKeyCode() == KeyEvent.KEYCODE_BACK) {
            if (event.getAction() == KeyEvent.ACTION_UP && !event.isCanceled()) {
                Mobile.back();
            }
            return true;
        }
        return super.dispatchKeyEvent(event);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        Mobile.back();
    }

    @Override
    protected void onPause() {
        super.onPause();
        Mobile.pause(); // 先存快照，之後系統隨時可能收掉程式
        view.suspendGame();
    }

    @Override
    protected void onResume() {
        super.onResume();
        view.resumeGame();
    }
}
