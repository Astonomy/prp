#include <WiFi.h>
#include <WiFiServer.h>

// WiFi 配置
const char* ssid = "milo";
const char* password = "szshs12345";

// 服务器端口
const int port = 8888;

// GPIO 引脚示例
const int out1 = 12;
const int out2 = 2;
const int out3 = 5;
const int out4 = 4;

int a = 255;
int b = 255;
int c = 255;
int d = 255;
int n = 0;

int test = 10;

WiFiServer server(port);

void setup() {
  Serial.println("Starting...");
  // 初始化串口通信
  Serial.begin(115200);

  // 初始化 pwm 引脚
  ledcSetup(out1, 5000, 8);
  ledcAttachPin(out1, out1);
  ledcSetup(out2, 5000, 8);
  ledcAttachPin(out2, out2);
  ledcSetup(out3, 5000, 8);
  ledcAttachPin(out3, out3);
  ledcSetup(out4, 5000, 8);
  ledcAttachPin(out4, out4);

  // 设置 PWM 输出为 255（关闭）
  ledcWrite(out1, a);
  ledcWrite(out2, b);
  ledcWrite(out3, c);
  ledcWrite(out4, d);



  // 连接到 WiFi 网络
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("WiFi connected");

  // 启动服务器
  server.begin();
  Serial.println("Server started");
  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());
}

void loop() {
  Serial.println("Waiting for client...");
  // 检查是否有客户端连接
  WiFiClient client = server.available();
  if (client) {
    Serial.println("Client connected");

    // 保持连接状态，持续接收数据
    while (client.connected()) {
      // 等待客户端发送数据
      if (client.available()) {
        // 读取客户端发送的数据
        String receivedData = client.readStringUntil('\n');
        receivedData.trim(); // 去除多余的空格和换行符
        Serial.print("Received: ");
        Serial.println(receivedData);

        // 分别配置四路pwm输出
        a = 255 - receivedData.toInt() / 1000 * 28;
        b = 255 - receivedData.toInt() % 1000 / 100 * 28;
        c = 255 - receivedData.toInt() % 100 / 10 * 28;
        d = 255 - receivedData.toInt() % 10 * 28;
        ledcWrite(out1, a);
        ledcWrite(out2, b);
        ledcWrite(out3, c);
        ledcWrite(out4, d);

        delay(1000); // 延时 1000 毫秒，避免过快的循环

        ledcWrite(out1, 255);
        ledcWrite(out2, 255);
        ledcWrite(out3, 255);
        ledcWrite(out4, 255);
      }
    }

    // 客户端断开连接
    Serial.println("Client disconnected");
  }
}