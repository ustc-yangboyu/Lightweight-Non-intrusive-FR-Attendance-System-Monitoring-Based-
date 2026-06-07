package com.lnifras.attendance;

import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Message;
import android.util.Log;
import android.view.View;
import android.widget.Button;
import android.widget.TextView;
import android.widget.Toast;

import androidx.activity.EdgeToEdge;
import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.concurrent.atomic.AtomicBoolean;

public class MainActivity extends AppCompatActivity implements View.OnClickListener{

    //private final Thread subThread=;

    private volatile boolean isListening = true;
    String user_name;
    private String recieve_string;
    private JSONObject json_recieve=new JSONObject();
    private String recieve_message;
    private SocketManager clnt_socket=new SocketManager();
    private final Handler mhandle=new Handler(Looper.myLooper()){
        @Override
        public void handleMessage(@NonNull Message msg) {
            if(msg.what==1)
            {
                Intent intent=new Intent(MainActivity.this, Login_success.class);
                intent.putExtra("clnt_socket",clnt_socket);
                intent.putExtra("user_name",user_name);
                isListening=false;
                try {
                    Thread.sleep(1000);
                } catch (InterruptedException e) {
                    throw new RuntimeException(e);
                }
                startActivity(intent);
                finish();
            }
        }
    };
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        TextView login_status=findViewById(R.id.login_status);
        if((user_name=getIntent().getStringExtra("user_name"))!=null)
            login_status.setText(user_name+"登录");
        else
            login_status.setText("未登录");
        if(getIntent().getSerializableExtra("clnt_socket")!=null)
            this.clnt_socket=(SocketManager) getIntent().getSerializableExtra("clnt_socket");
        Button login_in=findViewById(R.id.login_in);
        Button class_information=findViewById(R.id.class_information);
        Button login_out=findViewById(R.id.login_out);
        if(!clnt_socket.isconnected_my())
        {
            Log.e("clnt_socket","未连接");
            login_in.setOnClickListener(this);
        }
        else {
            Log.e("clnt_socket","已连接");
            class_information.setOnClickListener(this);
            login_out.setOnClickListener(this);
            new Thread(new Runnable() {
                @Override
                public void run() {
                    clnt_socket.settime(1000);
                    Log.e("Mainsub","start");
                    while(isListening)
                    {
                        try {
                            recieve_string=clnt_socket.recieveUft8();
                            if(recieve_string==null)
                                continue;
                            Log.e("Miansub","get one");
                            json_recieve=new JSONObject(recieve_string);
                        } catch (JSONException e) {
                            Log.e("Jsonerror","It can't be to json"+e.getMessage());
                        }
                        recieve_message=json_recieve.optString("type");
                        if(recieve_message.equals("confirm"))
                        {
                            Message message=new Message();
                            message.what=1;
                            mhandle.sendMessage(message);
                        }
                        Log.e("listen","get one");
                    }
                    Log.e("Mainsub","out");
                }
            }).start();
        }
    }

    @Override
    public void onClick(View v){
        if(v.getId()==R.id.login_in){
            Intent intent=new Intent(MainActivity.this,Login_in.class);
            startActivity(intent);
            finish();
        }
        if(v.getId()==R.id.class_information){
            Intent intent=new Intent(MainActivity.this, Information_page.class);
            intent.putExtra("clnt_socket",clnt_socket);
            intent.putExtra("user_name",user_name);
            isListening=false;
            try {
                Thread.sleep(1000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            startActivity(intent);
            finish();
        }
        if(v.getId()==R.id.login_out)
        {
            clnt_socket.close();
            isListening=false;
            try {
                Thread.sleep(1000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            startActivity(new Intent(MainActivity.this, MainActivity.class));
            finish();
        }
    }
}