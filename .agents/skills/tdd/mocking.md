<!-- 由 scripts/codex_sync.py 从 .claude/skills/tdd/mocking.md 生成，请勿手改 -->
# 何时使用替身

开发阶段的单元测试按需使用替身隔离依赖：

- 外部 API（支付、短信、邮件等）
- 数据库（单元测试 Mock，集成验收用隔离真实测试库）
- 时间与随机（注入 `Clock`、`Random`）
- 文件系统（视情况）

可以替身自己的 Repository、客户端或其他协作接口，使单元测试不依赖数据库、网络和容器。不要替身正在验证的目标逻辑；纯业务计算直接调用。断言结果和必要状态，不仅断言内部调用次数。

workspace Python验收不因位置独立就自动具备真实性，须明确实际应用与替身边界。必要内部集成验收保留被验证的实际组件，例如 SQL 和事务测试连接隔离 MySQL，不能 Mock 掉数据库；第三方替身需标明边界，真实第三方接入另做联调。

## 设计便于替换的接口

在系统边界上，设计容易替换和替身的接口：

**1. 依赖注入**

由外部传入依赖，而不是在内部创建：

```java
// 容易替身
public class PaymentProcessor {
    private final PaymentClient paymentClient;

    public PaymentProcessor(PaymentClient paymentClient) {
        this.paymentClient = paymentClient;
    }

    public PaymentResult process(Order order) {
        return paymentClient.charge(order.total());
    }
}

// 难以替身
public class PaymentProcessor {
    public PaymentResult process(Order order) {
        StripeClient client = new StripeClient(System.getenv("STRIPE_KEY"));
        return client.charge(order.total());
    }
}
```

时间、随机等易变依赖同样通过构造器注入（如 `Clock`），
测试中传入固定值，不在业务代码里直接调用 `LocalDateTime.now()`
或 `Math.random()`。

**2. 优先按操作拆分窄接口，而不是一个通用客户端**

为每个外部操作定义具体方法，避免在一个通用方法里做条件分支：

```java
// 好：每个方法可独立替身
public interface UserApi {
    User getUser(String id);
    List<Order> getOrders(String userId);
    Order createOrder(CreateOrderRequest request);
}

// 坏：替身时需要在 Mock 里写条件分支
public interface Api {
    <T> T call(String endpoint, Object request, Class<T> responseType);
}
```

按操作拆分的接口意味着：

- 每个替身只返回一种确定的形状
- 测试准备阶段没有条件逻辑
- 一眼能看出测试覆盖了哪些操作
- 每个操作都有独立类型

数据库集成验收不替身数据库，使用真实隔离测试库，例如 Testcontainers + MySQL，并自建、自清数据；单元测试通过 Mockito 隔离数据库、Redis、Kafka 和第三方服务。集成环境受阻时保留待验记录和恢复条件，不能改用 Mock 并宣称集成验收通过。
