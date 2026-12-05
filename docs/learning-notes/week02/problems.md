# 问题、错误和解决方案

## 问题1

现象：在测试并发Task.Group和as_completed时，整体速度比gather慢几秒

原因：使用同步循环去获取result过程中存在并发串行化问题，即在循环中获取结果

## 问题2

现象：在进行异步增删改查的时候一个session只能执行一次操作

原因：实际调用一个session只能支持一个begin顶级事务的绑定，所以再第二次使用begin创建就会抛出错误

## 问题3

在构建ORM对象时使用`user`这个保留关键字作为表名和列名，这在postgresql中是不建议的

原因：因为`USER`是postgresql的内置函数，如果用这个作为表名时任何地方写原生SQL需要加上双引号

## 问题4

设计ORMModel时，Messages的content属性设计为允许为空，本身是出于思维链content为空设计，但是在role为‘user’时空信息代表垃圾信息不应该存储
