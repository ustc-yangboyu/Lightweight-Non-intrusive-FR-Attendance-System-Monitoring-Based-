package com.lnifras.attendance;

import android.Manifest;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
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
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.List;

public class Login_success extends AppCompatActivity implements View.OnClickListener{

    private volatile boolean isListening=true;
    private Thread subTread=new Thread(new Runnable() {
        @Override
        public void run() {
            Log.e("Login_suc_sub","start");
            //接受数据
            while(isListening)
            {
                clnt_socket.settime(1000);
                recieve_string=clnt_socket.recieveUft8();

                if(recieve_string==null)
                    continue ;
                try {
                    json_recieve=new JSONObject(recieve_string);
                } catch (JSONException e) {
                    Log.e("Jsonerror","It can't be to json"+e.getMessage());
                }
                //解为json
                recieve_message=json_recieve.optString("type");
                Log.e("The message from server",recieve_message);
                if(recieve_message.equals("confirm_failed")) {
                    Message wrong_locate=new Message();
                    wrong_locate.what=0;
                    mhandle.sendMessage(wrong_locate);
                }
                else if(recieve_message.equals("confirm_success")){
                    Message success =new Message();
                    success.what=1;
                    mhandle.sendMessage(success);
                }else{
                    if(recieve_message.equals("logout"))
                    {
                        Message time_out=new Message();
                        time_out.what=2;
                        mhandle.sendMessage(time_out);
                    }
                    else {
                        Message server_error=new Message();
                        server_error.what=3;
                        mhandle.sendMessage(server_error);
                    }
                }
            }
        }
    });
    private String user_name;
    private JSONObject json_send=new JSONObject();
    private JSONObject json_location=new JSONObject();
    private JSONObject json_recieve;
    private double longitude;
    private double latitude;
    private LocationManager locationManager;
    private String locationProvider;
    private static final int PERMISSION_REQUEST_CODE = 1;
    private String recieve_message;
    private SocketManager clnt_socket;
    private TextView Text_messge;
    private String recieve_string;
    private Handler mhandle=new Handler(Looper.myLooper()){
        @Override
        public void handleMessage(@NonNull Message msg) {
            super.handleMessage(msg);
            if(msg.what==0)
                Text_messge.setText("位置错误,请重新登录");
            if(msg.what==1){
                Intent intent=new Intent(Login_success.this, Information_page.class);
                intent.putExtra("clnt_socket",clnt_socket);
                intent.putExtra("user_name",user_name);
                isListening=false;
                try {
                    Thread.sleep(1000);
                } catch (InterruptedException e) {
                    throw new RuntimeException(e);
                }
                startActivity(intent);
                close_all();
                finish();
            }
            if(msg.what==2)
                Text_messge.setText("超时");
            if(msg.what==3)
                Text_messge.setText("服务器错误请重新登录");
        }
    };
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_login_success);

        locationManager = (LocationManager) getSystemService(Context.LOCATION_SERVICE);

        Text_messge=findViewById(R.id.Text_message);
        Button Button_Location=findViewById(R.id.Button_Location);
        Button Button_Cancel=findViewById(R.id.Button_Cancel);
        Button_Location.setOnClickListener(this);
        Button_Cancel.setOnClickListener(this);

        //接受数据
        this.clnt_socket=(SocketManager) getIntent().getSerializableExtra("clnt_socket");
        this.user_name=getIntent().getStringExtra("user_name");
        this.clnt_socket.settime(0);

        /*// 检查权限
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION)
                != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this,
                    new String[]{Manifest.permission.ACCESS_FINE_LOCATION},
                    PERMISSION_REQUEST_CODE);
        }*/
        subTread.start();

    }
    @Override
    public void onClick(View v){
        if(v.getId()==R.id.Button_Cancel)
        {
            Intent intent=new Intent(Login_success.this,MainActivity.class);
            intent.putExtra("clnt_socket",clnt_socket);
            intent.putExtra("user_name",user_name);
            isListening=false;
            startActivity(intent);
            close_all();
            finish();
        }
        else{
            getLocation();
            /*new Thread(new Runnable() {
                @Override
                public void run() {
                    //接受数据
                    recieve_string=clnt_socket.recieveUft8();

                    if(recieve_string==null)
                        return ;
                    try {
                        json_recieve=new JSONObject(recieve_string);
                    } catch (JSONException e) {
                        Log.e("Jsonerror","It can't be to json"+e.getMessage());
                    }
                    //解为json
                    recieve_message=json_recieve.optString("type");
                    Log.e("The message from server",recieve_message);
                    if(recieve_message.equals("confirm_failed")) {
                        Message wrong_locate=new Message();
                        wrong_locate.what=0;
                        mhandle.sendMessage(wrong_locate);
                    }
                    else if(recieve_message.equals("confirm_success")){
                        Message success =new Message();
                        success.what=1;
                        mhandle.sendMessage(success);
                    }else{
                        if(recieve_message.equals("logout"))
                        {
                            Message time_out=new Message();
                            time_out.what=2;
                            mhandle.sendMessage(time_out);
                        }
                        else {
                            Message server_error=new Message();
                            server_error.what=3;
                            mhandle.sendMessage(server_error);
                        }
                    }
                }
            }).start();*/
        }
    }

    //获得位置
    private void getLocation() {

        // 获取位置提供器
        List<String> providers = locationManager.getProviders(true);
        if (providers.contains(LocationManager.GPS_PROVIDER)) {
            locationProvider = LocationManager.GPS_PROVIDER;
        } else if (providers.contains(LocationManager.NETWORK_PROVIDER)) {
            locationProvider = LocationManager.NETWORK_PROVIDER;
        } else {
            Toast.makeText(this, "没有可用的位置提供器", Toast.LENGTH_SHORT).show();
        }
        // 检查权限
        if (ActivityCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION)
                != PackageManager.PERMISSION_GRANTED) {
            Toast.makeText(this, "请授予位置权限", Toast.LENGTH_SHORT).show();
            return;
        }

        // 获取最后已知位置
        Location location = locationManager.getLastKnownLocation(locationProvider);
        if (location != null) {
            location.getAccuracy();
            longitude=location.getLongitude();
            latitude=location.getLatitude();
            new Thread(new Runnable() {
                @Override
                public void run() {
                    if(clnt_socket.isconnected_my()) {
                        //将数据装入json中
                        try {
                            json_location.put("X",longitude);
                            json_location.put("Y",latitude);
                            json_send.put("type","confirm");
                            json_send.put("ID",user_name);
                            json_send.put("Location",json_location);
                        } catch (JSONException e) {
                            Log.e("Jsonerror","It can't be put to json"+e.getMessage());
                        }
                        //发送数据
                        clnt_socket.sendmessage(json_send.toString());
                    }
                    else
                        Toast.makeText(Login_success.this,"连接已断开，请重新登录",Toast.LENGTH_SHORT).show();
                }
            }).start();

        } else {
            // 注册位置监听器
            locationManager.requestLocationUpdates(locationProvider, 1000, 1, locationListener);
            //positionTextView.setText("正在获取位置...");
        }
    }

    private final LocationListener locationListener = new LocationListener() {
        @Override
        public void onLocationChanged(Location location) {
            location.getAccuracy();
            longitude=location.getLongitude();
            latitude=location.getLatitude();
            // 获取到位置后移除监听器
            new Thread(new Runnable() {
                @Override
                public void run() {
                    if(clnt_socket.isconnected_my()) {
                        //将数据装入json中
                        try {
                            json_location.put("X",longitude);
                            json_location.put("Y",latitude);
                            json_send.put("type","confirm");
                            json_send.put("ID",user_name);
                            json_send.put("Location",json_location);
                        } catch (JSONException e) {
                            throw new RuntimeException(e);
                        }
                        clnt_socket.sendmessage(json_send.toString());
                    }
                    else
                        Toast.makeText(Login_success.this,"连接已断开，请重新登录",Toast.LENGTH_SHORT).show();
                }
            }).start();
            if (ActivityCompat.checkSelfPermission(Login_success.this, Manifest.permission.ACCESS_FINE_LOCATION)
                    == PackageManager.PERMISSION_GRANTED) {
                locationManager.removeUpdates(this);
            }
        }

        @Override
        public void onStatusChanged(String provider, int status, Bundle extras) {}

        @Override
        public void onProviderEnabled(String provider) {}

        @Override
        public void onProviderDisabled(String provider) {}
    };

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == PERMISSION_REQUEST_CODE) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                Toast.makeText(this, "权限已授予", Toast.LENGTH_SHORT).show();
            } else {
                Toast.makeText(this, "权限被拒绝", Toast.LENGTH_SHORT).show();
            }
        }
    }

    public  void close_all(){
        if (locationManager != null) {
            locationManager.removeUpdates(locationListener);
        }
    }

}

