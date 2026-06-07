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


import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;

import androidx.core.view.ViewCompat;

import com.google.gson.Gson;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.List;


public class Information_page extends AppCompatActivity implements View.OnClickListener{

    private volatile boolean islistening=true;
    private Thread subThread_listen=new Thread(new Runnable() {
        @Override
        public void run() {
            clnt_socket.settime(1000);
            while(islistening){
                //接受
                recieve_string=clnt_socket.recieveUft8();
                //Log.e("recieve_string",recieve_string);
                if(recieve_string==null)
                    continue;
                try {
                    json_recieve=new JSONObject(recieve_string);
                } catch (JSONException e) {
                    Log.e("json","It's not a json message");
                }
                recievemessage=json_recieve.optString("type");
                if(recievemessage.equals("info")){
                    JSONArray jsonArray=new JSONArray();
                    try {
                        Log.e("recieve","get");
                        jsonArray=json_recieve.getJSONArray("info");
                        Log.e("open json","get it");
                    } catch (JSONException e) {
                        Log.e("JSON","Info don't in it");
                    }
                    Gson gson=new Gson();
                    try {
                        for (int i = 0; i < jsonArray.length(); i++) {
                            student_information[i] = gson.fromJson(jsonArray.getJSONObject(i).toString(), Student_Information.class);
                            Log.e("The "+i+" lesson",student_information[i].toString());
                            Message message=new Message();
                            message.what=i;
                            message.obj=student_information[i];
                            Log.e("mhandle","send "+i);
                            mhandle.sendMessage(message);
                        }
                    }catch (JSONException e){
                        Log.e("Jsonerror","It can't be to json");
                    }
                }
                else if(recievemessage.equals("confirm")){
                    Message to_location=new Message();
                    to_location.what=4;
                    mhandle.sendMessage(to_location);
                }else{
                    Message server_error=new Message();
                    server_error.what=5;
                    mhandle.sendMessage(server_error);
                }
            }
        }
    });
    private String recieve_string;
    private String recievemessage;
    private String user_name;
    private JSONObject json_send=new JSONObject();
    private JSONObject json_recieve;
    private SocketManager clnt_socket;
    private TextView Text_class1;
    private TextView Text_class2;
    private TextView Text_class3;
    private TextView Text_class4;
    private final Student_Information[] student_information=new Student_Information[4];
    private Handler mhandle=new Handler(Looper.myLooper()){
        @Override
        public void handleMessage(@NonNull Message msg) {
            super.handleMessage(msg);
            if(msg.what==0){
                student_information[0]=(Student_Information) msg.obj;
                Text_class1.setText(student_information[0].toString());
            }
            if(msg.what==1){
                student_information[1]=(Student_Information) msg.obj;
                Text_class2.setText(student_information[1].toString());
            }
            if(msg.what==2){
                student_information[2]=(Student_Information) msg.obj;
                Text_class3.setText(student_information[2].toString());
            }
            if(msg.what==3){
                student_information[3]=(Student_Information) msg.obj;
                Text_class4.setText(student_information[3].toString());
            }
            if(msg.what==4){
                Intent intent=new Intent(Information_page.this,Login_success.class);
                intent.putExtra("clnt_socket",clnt_socket);
                intent.putExtra("user_name",user_name);
                islistening=false;
                try {
                    Thread.sleep(1000);
                } catch (InterruptedException e) {
                    throw new RuntimeException(e);
                }
                startActivity(intent);
                finish();
            }
            if(msg.what==5)
                Toast.makeText(Information_page.this,"服务器错误",Toast.LENGTH_SHORT).show();
        }
    };
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_information_page);
        Text_class1=findViewById(R.id.Text_class1);
        Text_class2=findViewById(R.id.Text_class2);
        Text_class3=findViewById(R.id.Text_class3);
        Text_class4=findViewById(R.id.Text_class4);
        Button Button_Get=findViewById(R.id.Button_Get);
        Button_Get.setOnClickListener(this);
        Button Button_Cancel=findViewById(R.id.Button_Cancel);
        Button_Cancel.setOnClickListener(this);
        this.user_name=getIntent().getStringExtra("user_name");
        this.clnt_socket=(SocketManager) getIntent().getSerializableExtra("clnt_socket");
        subThread_listen.start();
    }
    public void onClick(View v){
        if (v.getId()==R.id.Button_Get) {
            new Thread(new Runnable() {
                @Override
                public void run() {
                    //装入json
                    try {
                        json_send.put("type", "request");
                        json_send.put("ID", user_name);
                    } catch (JSONException e) {
                        Log.e("json", "can't turn it to json");
                    }
                    //发送
                    clnt_socket.sendmessage(json_send.toString());
                }
            }).start();
        }
        else{
            Intent intent=new Intent(this,MainActivity.class);
            intent.putExtra("clnt_socket",clnt_socket);
            intent.putExtra("user_name",user_name);
            islistening=false;
            try {
                Thread.sleep(1000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            startActivity(intent);
            finish();
        }
    }
}