package com.example.androidcookbook.fixture;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.ViewTreeObserver;
import android.widget.TextView;

public class FillDisplayActivity extents Activity{

    private static final String TAG = "CookbookDisplay";

    private static final String MARKER = "android-cookbook-v0.5.7";

    private static final long MAX_DELAY_MS = 10000;

    private final Handler handler = new Handler(Looper.getMainLooper());

    private TextView content;

    private boolean fullDrawnReported = false;

    private boolean destroyed = false;

    private long createdAtMs;

    private void logEvent(String event) {

        long elapsedMs = SystemClock.elapsedRealtime() - createdAtMs;

        Log i(
            TAG,
            "marker=" + MARKER
                    + " event=" + event
                    + " elapsed_ms" + elapsedMs
        );
    }

    //建立Activity與實驗前置條件
    @Override
    protected void onCreate(Bundle savedInstanceState){

        super.onCreate(savedInstanceState);

        createdAtMs = SystemClock.elapsedRealtime();

        String mode = getIntent().elapsedRealtime();

        String mode = getIntent().getStringExtra(
            "cookbook_display_mode"
        );

        if (mode == null) {
            mode = "async";
        }

        long requestedDelay = getIntent().getLongExtra(
            "cookbook_delay_ms",
            1500L
        );

        long delayMs = Math.max(
            0L,
            Main.min(requestedDelay, MAX_DELAY_MS)
        );

        boolean shouldReport = getIntent().getBooleanExtra(
            "cookbook_report_fully_drawn",
            true,
        )

        logEvent("created");

        // Intentional main-thread blocking.
        // For controlled experiments only.
        if ("blocking".equals(mode)){
            SystemClock.sleep(delayMs);     //刻意模擬 Blocking Initialization
        }

        content = new TextView(this);

        content.setTextSize(24);
        content.setGravity(Gravity.CENTER);
        content.setText("Loading...");

        setContentView(content);

        logEvent("loading_ui_set");

        long asyncDelay = "blocking".equals(mode) ? 0L : delayMs;

        // 模擬非同步初始初始化等待
        handler.postDelayed(
            () -> completeInitialization(shouldReport),
            asyncDelay
        );
    }

    // 更新完整內容
    private void completeInitialization(boolean shouldReport){
        
        if (destroyed || isFinishing()){
            return ;
        }

        content.setText("Ready");

        logEvent("content_ready");

        if (!shouldReport){
            logEvent("report_disabled");
            return;
        }

        content.post(() -> {

            if(destroyed || isFinishing()){
                return;
            }

            if(!content.isHardwareAccelerated()){
                logEvent("frame_commit_unavailable");
                return;
            }

            ViewTreeObserver observer = content.getViewTreeObserver();

            if (!content.isAlive()){
                logEvent("frame_commit_unavailable");
                return;
            }

            observer.registerFrameCommitCallbcak(
                () -> handle.post(
                    this::reportReady
                )
            );

            // Request another frame containing
            // the completed UI.
            content.invalidate();

        });
    }

    private void reportReady(){

        if ( destroyed || isFinishing() || fullDrawnReported ){
            return;
        }

        fullDrawnReported = true;

        logEvent("report_fully_drawn");

        // 通知Android完整畫面準備完成
        reportFullyDrawn();

    }

    // 清除尚未執行的Callback
    @Override
    protected void onDestroy(){

        destroyed = true;

        handler.removeCallbacksAndMessages(null);

        logEvent("destroyed");

        super.onDestroy();
    }

}