// SPDX-License-Identifier: LicenseRef-RRSAL-1.0
package io.github.wicanr2.uukrulcht.app;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Locale;

import go.Seq;
import io.github.wicanr2.uukrulcht.mobile.EbitenView;
import io.github.wicanr2.uukrulcht.mobile.Mobile;

/** Android 外殼（docs/spec/016）。資源與遊戲都在 Go 端，這裡只轉送觸控與生命週期，並處理找不到原版的時候。 */
public class MainActivity extends Activity {
    private static final int PICK = 1;
    private static final long BIGGEST = 64L << 20; // 原版的 zip 不到 1 MB，選錯檔案時不要塞滿手機

    private final Handler timer = new Handler(Looper.getMainLooper());
    private EbitenView view;
    private View panel;
    private TextView text;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        // 要先交出 Context，Ebitengine 才讀得到螢幕密度；少了這步畫面全黑。
        Seq.setContext(getApplicationContext());
        view = new EbitenView(this);
        FrameLayout frame = safeFrame(view);
        setContentView(frame);
        Mobile.start(getFilesDir().getAbsolutePath(), Locale.getDefault().toLanguageTag());
        buildPanel(frame); // 按鈕的語言由 start 決定
    }

    /** 開不起來時蓋在遊戲上面的說明。公開版不含原版，第一次開啟就會看到。 */
    private void buildPanel(FrameLayout frame) {
        int gap = Math.round(24 * getResources().getDisplayMetrics().density);
        text = new TextView(this);
        text.setTextColor(Color.WHITE);
        text.setTextSize(17);
        text.setPadding(0, 0, 0, gap);
        Button pick = new Button(this);
        pick.setText(Mobile.say("選擇 zip"));
        pick.setAllCaps(false);
        pick.setMinHeight(2 * gap);
        pick.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                pick();
            }
        });
        LinearLayout all = new LinearLayout(this);
        all.setOrientation(LinearLayout.VERTICAL);
        all.setGravity(Gravity.CENTER);
        all.setPadding(gap, gap, gap, gap);
        all.setBackgroundColor(Color.BLACK);
        int wrap = ViewGroup.LayoutParams.WRAP_CONTENT;
        all.addView(text, new LinearLayout.LayoutParams(wrap, wrap));
        all.addView(pick, new LinearLayout.LayoutParams(wrap, wrap));
        all.setVisibility(View.GONE);
        panel = all;
        frame.addView(all, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    private final Runnable refresh = new Runnable() {
        @Override
        public void run() {
            String problem = Mobile.problem();
            panel.setVisibility(problem.isEmpty() ? View.GONE : View.VISIBLE);
            if (!problem.contentEquals(text.getText())) {
                text.setText(problem);
            }
            timer.postDelayed(this, 500);
        }
    };

    private boolean stuck() {
        return panel.getVisibility() == View.VISIBLE;
    }

    private void pick() {
        Intent open = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                .putExtra(Intent.EXTRA_MIME_TYPES, new String[] {"application/zip", "application/x-zip-compressed", "application/octet-stream"});
        try {
            startActivityForResult(open, PICK);
        } catch (ActivityNotFoundException e) {
            Log.e("uukrul", "沒有檔案選擇器", e);
        }
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        final Uri from = request == PICK && result == RESULT_OK && data != null ? data.getData() : null;
        if (from == null) {
            return;
        }
        new Thread() { // 檔案可能在雲端，不能卡住介面
            @Override
            public void run() {
                try {
                    copy(from);
                } catch (IOException | RuntimeException e) { // 選檔器給的檔案可能已經讀不到
                    Log.e("uukrul", "複製不了選到的檔案", e);
                }
                Mobile.retry();
            }
        }.start();
    }

    /** 固定用同一個檔名，重選時蓋掉上次選的。複製完才改名，中斷了不會留下半個 zip。 */
    private void copy(Uri from) throws IOException {
        File home = new File(getFilesDir(), "uukrul-cht");
        File to = new File(home, "original.zip");
        if (!home.isDirectory() && !home.mkdirs() || to.exists() && !to.delete()) {
            throw new IOException("寫不進 " + home);
        }
        File part = File.createTempFile("pick", null, getCacheDir()); // 中斷了由系統清掉
        try (InputStream in = getContentResolver().openInputStream(from); OutputStream out = new FileOutputStream(part)) {
            if (in == null) {
                throw new IOException("讀不到檔案");
            }
            byte[] some = new byte[1 << 16];
            long all = 0;
            for (int n; (n = in.read(some)) > 0; ) {
                all += n;
                if (all > BIGGEST) {
                    part.delete();
                    throw new IOException("檔案太大");
                }
                out.write(some, 0, n);
            }
        }
        if (!part.renameTo(to)) {
            throw new IOException("改不了名");
        }
    }

    /** 避開手勢列與瀏海，內縮的地方留黑。API 30 起要自己處理，不處理時手勢列會蓋住下緣的按鈕。 */
    private FrameLayout safeFrame(View game) {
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
        if (stuck()) { // 說明蓋著的時候，讓系統的按鈕收得到
            return super.dispatchTouchEvent(event);
        }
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

    /** 返回鍵交給遊戲當 Esc，說明蓋著的時候離開 App。EbitenView 會吃掉所有按鍵，所以在分派前攔下。 */
    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        if (event.getKeyCode() == KeyEvent.KEYCODE_BACK) {
            if (event.getAction() == KeyEvent.ACTION_UP && !event.isCanceled()) {
                onBackPressed();
            }
            return true;
        }
        return super.dispatchKeyEvent(event);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (stuck()) {
            super.onBackPressed();
        } else {
            Mobile.back();
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        timer.removeCallbacks(refresh);
        Mobile.pause(); // 先存快照，之後系統隨時可能收掉程式
        view.suspendGame();
    }

    @Override
    protected void onResume() {
        super.onResume();
        view.resumeGame();
        timer.post(refresh);
    }
}
