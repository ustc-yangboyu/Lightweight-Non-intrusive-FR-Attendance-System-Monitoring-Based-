package com.lnifras.attendance;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.nio.charset.StandardCharsets;

public class MD5Util {

    /**
     * MD5加密方法
     * @param input 原始字符串
     * @return 32位小写MD5字符串
     * @throws RuntimeException 当MD5算法不可用时
     */
    public static String encode(String input) {
        // 参数校验
        if (input == null) {
            throw new IllegalArgumentException("Input string cannot be null");
        }

        try {
            // 1. 获取MessageDigest实例
            MessageDigest md = MessageDigest.getInstance("MD5");

            // 2. 将字符串转换为字节数组(必须指定编码)
            byte[] inputBytes = input.getBytes(StandardCharsets.UTF_8);

            // 3. 计算哈希值
            byte[] hashBytes = md.digest(inputBytes);

            // 4. 将字节数组转换为十六进制表示
            return bytesToHex(hashBytes);

        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException("MD5 algorithm not available", e);
        }
    }

    /**
     * 字节数组转十六进制字符串
     */
    private static String bytesToHex(byte[] bytes) {
        StringBuilder hexString = new StringBuilder();
        for (byte b : bytes) {
            String hex = Integer.toHexString(0xff & b);
            if (hex.length() == 1) {
                hexString.append('0');
            }
            hexString.append(hex);
        }
        return hexString.toString();
    }

    /**
     * 测试主方法
     */
    public static void main(String[] args) {
        String testString = "hello";
        String md5Hash = encode(testString);
        System.out.println("原始字符串: " + testString);
        System.out.println("MD5加密结果: " + md5Hash);
        // 输出示例: hello → 5d41402abc4b2a76b9719d911017c592
    }
}
