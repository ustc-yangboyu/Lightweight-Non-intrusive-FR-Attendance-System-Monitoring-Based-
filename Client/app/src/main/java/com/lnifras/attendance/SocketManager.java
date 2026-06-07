package com.lnifras.attendance;

import android.util.Log;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.io.Serializable;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.SocketException;
import java.nio.charset.StandardCharsets;

/**
 * 客户端 Socket 管理。
 * <p>
 * 服务端地址不再硬编码，统一从 {@link BuildConfig} 读取，构建时由
 * {@code local.properties} 中的 {@code server.host} / {@code server.port}
 * 注入；{@code local.properties} 已被 .gitignore 排除，避免 IP 泄漏。
 * <p>
 * 也允许在运行时通过 {@link #setServerEndpoint(String, int)} 覆盖，
 * 方便切换测试环境。
 *
 * @author jack
 */
public class SocketManager implements Serializable {
    private static final String TAG = "SocketManager";
    private static final String FILE_NAME = "photo.png";
    private static final int CONNECT_TIMEOUT_MS = 2000;

    /** 默认值来自 BuildConfig（构建时注入），但允许运行时覆盖。 */
    private static String serverHost = BuildConfig.SERVER_HOST;
    private static int serverPort = BuildConfig.SERVER_PORT;

    private static Socket socket = new Socket();
    private static BufferedReader input = null;
    private static BufferedReader input_utf8 = null;
    private static PrintWriter output = null;

    public SocketManager() {
    }

    /**
     * 运行时切换服务端地址（例如让用户在登录页输入）。
     * 调用前请确保连接已断开。
     */
    public static void setServerEndpoint(String host, int port) {
        if (host == null || host.isEmpty()) {
            throw new IllegalArgumentException("host must not be empty");
        }
        if (port <= 0 || port > 65535) {
            throw new IllegalArgumentException("port out of range: " + port);
        }
        serverHost = host;
        serverPort = port;
    }

    public static String getServerHost() {
        return serverHost;
    }

    public static int getServerPort() {
        return serverPort;
    }

    public boolean SetSocket() {
        try {
            socket = new Socket();
            socket.connect(new InetSocketAddress(serverHost, serverPort), CONNECT_TIMEOUT_MS);
            input = new BufferedReader(new InputStreamReader(socket.getInputStream()));
            output = new PrintWriter(socket.getOutputStream(), true);
            input_utf8 = new BufferedReader(
                    new InputStreamReader(socket.getInputStream(), StandardCharsets.UTF_8));
            return true;
        } catch (SocketException e) {
            // 不打印 host/port，避免日志里泄漏服务器地址
            Log.e(TAG, "Socket create error: " + e.getMessage());
        } catch (IOException e) {
            Log.e(TAG, "IO error on connect: " + e.getMessage());
        }
        return false;
    }

    public boolean sendmessage(String message) {
        if (message != null && output != null) {
            output.println(message);
            return true;
        } else {
            return false;
        }
    }

    public String recievemessage() {
        try {
            if (input != null) {
                return input.readLine();
            } else {
                return null;
            }
        } catch (IOException e) {
            Log.e(TAG, "IO error on read: " + e.getMessage());
            return null;
        }
    }

    public String recieveUft8() {
        try {
            if (input_utf8 != null) {
                return input_utf8.readLine();
            } else {
                return null;
            }
        } catch (IOException e) {
            Log.e(TAG, "recieve error: " + e.getMessage());
            return null;
        }
    }

    public boolean close() {
        try {
            socket.close();
            input.close();
            output.close();
            socket = new Socket();
            input = null;
            output = null;
            return true;
        } catch (IOException e) {
            Log.e(TAG, "Close error: " + e.getMessage());
            return false;
        }
    }

    public boolean isconnected_my() {
        return socket != null &&
                socket.isConnected() &&
                !socket.isClosed();
    }

    public boolean isready() {
        try {
            return input.ready();
        } catch (IOException e) {
            Log.e(TAG, "IO error in ready");
            return false;
        }
    }

    public boolean clean_output() {
        try {
            while (input.ready()) {
                // 读取并丢弃，相当于刷新
                input.read();
            }
            return true;
        } catch (IOException e) {
            Log.e(TAG, "IO error in clean_output: " + e.getMessage());
            return false;
        }
    }

    public void settime(int times) {
        try {
            socket.setSoTimeout(times);
        } catch (SocketException e) {
            Log.e(TAG, "set timeout failed: " + e.getMessage());
        }
    }
}
