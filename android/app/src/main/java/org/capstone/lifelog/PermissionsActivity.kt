package org.capstone.lifelog

import android.app.Activity
import android.os.Bundle
import android.widget.TextView

class PermissionsActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(TextView(this).apply {
            text = "라이프로그는 최근 7일 걸음·심박·수면을 읽습니다. 전송을 확인하면 입력한 서버에 저장하며 앱에서 삭제할 수 있습니다."
            setPadding(32, 64, 32, 32)
        })
    }
}
