package com.lnifras.attendance;

import static com.lnifras.attendance.MD5Util.encode;

import static java.lang.Thread.sleep;

import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Message;
import android.util.Log;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.ThemedSpinnerAdapter;
import android.widget.Toast;


import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;


public class Login_in extends AppCompatActivity implements View.OnClickListener{

    private volatile boolean islistening=false;

    private JSONObject json_recieve;
    private JSONObject json_send=new JSONObject();
    private SocketManager clnt_socket=new SocketManager();
    private EditText username;
    private EditText userpassword;
    private TextView Text_message;
    private String recievemessage="";
    private String user_name;
    private String user_password;
    private String password_encode;
    private String recieve_string;

    private Handler mhandle=new Handler(Looper.myLooper()){
        @Override
        public void handleMessage(@NonNull Message msg) {
            super.handleMessage(msg);
            if(msg.what>=0)
            {
                if(msg.what==3)
                    Text_message.setText("服务器错误请重新登录");
                if(msg.what==0)
                    Text_message.setText("连接服务器错误");
                if(msg.what==1)
                    Text_message.setText("用户名或密码错误");
                if(msg.what==2)
                    Text_message.setText("获取信息超时");
                if(msg.what==4) {
                    //跳转页面
                    Intent intent=new Intent(Login_in.this, MainActivity.class);
                    intent.putExtra("clnt_socket",clnt_socket);
                    intent.putExtra("user_name",user_name);
                    try {
                        sleep(1000);
                    } catch (InterruptedException e) {
                        throw new RuntimeException(e);
                    }
                    startActivity(intent);
                    Toast.makeText(Login_in.this,"登录成功",Toast.LENGTH_SHORT).show();
                    finish();
                }
            }
            else
            {
                startActivity(new Intent(Login_in.this, MainActivity.class));
                finish();
            }
        }
    };
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_login_in);
        Button Button_OK=findViewById(R.id.Button_OK);
        Button Button_Cancel=findViewById(R.id.Button_Cancel);
        Button_OK.setOnClickListener(this);
        Button_Cancel.setOnClickListener(this);
        username=findViewById(R.id.username);
        Text_message=findViewById(R.id.Text_message);
        userpassword=findViewById(R.id.password);
    }
    @Override
    public void onClick(View v){
        user_password=userpassword.getText().toString();
        user_name=username.getText().toString();
        password_encode=encode(user_password);

        //装数据到json中
        try {
            json_send.put("type","login");
            json_send.put("ID",user_name);
            json_send.put("Password_MD5",password_encode);
            json_send.put("Password_len",user_password.length());
        } catch (JSONException e) {
            Log.e("Jsonerror","It can't be put to json"+e.getMessage());
        }

        Log.e("Edit",user_name);
        if(v.getId()==R.id.Button_Cancel){
            Text_message.setText("");
            new Thread(new Runnable() {
                @Override
                public void run() {
                    if(clnt_socket.isconnected_my())
                        clnt_socket.close();
                    username.setText("");
                    userpassword.setText("");
                    Message Cancel_login=new Message();
                    Cancel_login.what=-1;
                    mhandle.sendMessage(Cancel_login);
                }
            }).start();
        }
        if(v.getId()==R.id.Button_OK){
            Text_message.setText("");
            if(user_name.isEmpty() || user_password.isEmpty()){
                Toast.makeText(Login_in.this,"用户名或密码不能为空",Toast.LENGTH_SHORT).show();
            }else{
                new Thread(new Runnable() {
                    @Override
                    public void run() {
                        boolean isconnected=true;
                        if(!clnt_socket.isconnected_my()){
                            Log.e("connect","start");
                            if(!clnt_socket.SetSocket()){
                                Log.e("connect","error");
                                Message create_error=new Message();
                                create_error.what=0;
                                mhandle.sendMessage(create_error);
                                isconnected=false;
                            }
                        }

                        if(isconnected) {
                            clnt_socket.settime(0);
                            clnt_socket.clean_output();
                            clnt_socket.sendmessage(json_send.toString());
                            recieve_string = clnt_socket.recieveUft8();

                            try {
                                json_recieve=new JSONObject(recieve_string);
                            } catch (JSONException e) {
                                Log.e("Jsonerror","It can't be to json"+e.getMessage());
                            }

                            Log.e("Edit", user_name );
                            //检测是否是null
                            if (json_recieve.opt("type")==null) {
                                Message login_error = new Message();
                                login_error.what = 3;
                                mhandle.sendMessage(login_error);
                            } else {
                                recievemessage= json_recieve.optString("type");
                                Log.e("The meesage from server",recievemessage);
                                if (recievemessage.equals("login_success")) {
                                    Message success = new Message();
                                    success.what = 4;
                                    mhandle.sendMessage(success);
                                } else {
                                    if (recievemessage.equals("logout")) {
                                        Message time_error = new Message();
                                        time_error.what = 2;
                                        mhandle.sendMessage(time_error);
                                    }
                                    else if (recievemessage.equals("login_failed")) {
                                        Message login_error = new Message();
                                        login_error.what = 1;
                                        mhandle.sendMessage(login_error);
                                    }
                                    else {
                                        Message login_error = new Message();
                                        login_error.what = 3;
                                        mhandle.sendMessage(login_error);
                                    }
                                }
                            }
                        }
                        Log.e("Login_insub","out");
                    }
                }).start();
            }
        }
    }
}

