package org.capstone.lifelog

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import org.capstone.lifelog.data.HealthConnectDataSource
import org.capstone.lifelog.data.LifelogApiGateway
import org.capstone.lifelog.data.SharedPreferencesLocalDraftStore
import org.capstone.lifelog.data.readPermissions
import org.capstone.lifelog.domain.LifelogUseCases
import org.capstone.lifelog.ui.LifelogScreen
import org.capstone.lifelog.ui.LifelogViewModel

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val useCases = LifelogUseCases(
            store = SharedPreferencesLocalDraftStore(applicationContext),
            gateway = LifelogApiGateway(),
            healthSource = HealthConnectDataSource(applicationContext)
        )
        val factory = object : ViewModelProvider.Factory {
            @Suppress("UNCHECKED_CAST")
            override fun <T : ViewModel> create(modelClass: Class<T>): T =
                LifelogViewModel(useCases = useCases) as T
        }
        val model = ViewModelProvider(this, factory)[LifelogViewModel::class.java]
        setContent { LifelogScreen(model, readPermissions.values.toTypedArray()) }
    }
}
