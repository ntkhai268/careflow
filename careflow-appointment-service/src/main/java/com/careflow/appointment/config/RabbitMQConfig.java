package com.careflow.appointment.config;

import com.careflow.common.constants.AppConstants;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.QueueBuilder;
import org.springframework.amqp.support.converter.Jackson2JsonMessageConverter;
import org.springframework.amqp.support.converter.MessageConverter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.Map;

@Configuration
public class RabbitMQConfig {
    public static final String QUEUE_CHECK_IN = "appointment.queue.checked-in";

    @Bean
    public Declarables checkInTopology() {
        var exchange = new TopicExchange(AppConstants.EXCHANGE_QUEUE, true, false);
        var deadExchange = new DirectExchange(DLX, true, false);
        var dead = QueueBuilder.durable(QUEUE_CHECK_IN + ".dlq").build();
        var input = QueueBuilder.durable(QUEUE_CHECK_IN)
                .deadLetterExchange(DLX).deadLetterRoutingKey(dead.getName()).build();
        return new Declarables(input, dead,
                BindingBuilder.bind(input).to(exchange).with(AppConstants.RK_QUEUE_CHECKED_IN),
                BindingBuilder.bind(dead).to(deadExchange).with(dead.getName()));
    }


    public static final String QUEUE_APPOINTMENT_CREATED = "queue.appointment.created";
    public static final String QUEUE_APPOINTMENT_CANCELLED = "queue.appointment.cancelled";

    public static final String EXCHANGE_CONSULTATION = AppConstants.EXCHANGE_CONSULTATION;
    public static final String ROUTING_KEY_CONSULTATION_COMPLETED = AppConstants.RK_CONSULTATION_COMPLETED;
    public static final String QUEUE_CONSULTATION_COMPLETED = "queue.appointment.consultation.completed";
    public static final String QUEUE_APPOINTMENT_NO_SHOW = "appointment.queue.no-show";
    private static final String QUEUE_APPOINTMENT_NO_SHOW_DLQ = "appointment.queue.no-show.dlq";
    private static final String DLX = "careflow.dlx";

    @Bean
    public TopicExchange appointmentExchange() {
        return new TopicExchange(AppConstants.EXCHANGE_APPOINTMENT);
    }

    @Bean
    public TopicExchange consultationExchange() {
        return new TopicExchange(EXCHANGE_CONSULTATION);
    }

    @Bean
    public Declarables queueNoShowTopology() {
        TopicExchange queueExchange = new TopicExchange(AppConstants.EXCHANGE_QUEUE, true, false);
        DirectExchange deadLetterExchange = new DirectExchange(DLX, true, false);
        Queue input = QueueBuilder.durable(QUEUE_APPOINTMENT_NO_SHOW)
                .withArguments(Map.of("x-dead-letter-exchange", DLX,
                        "x-dead-letter-routing-key", QUEUE_APPOINTMENT_NO_SHOW_DLQ))
                .build();
        Queue dead = QueueBuilder.durable(QUEUE_APPOINTMENT_NO_SHOW_DLQ).build();
        Binding inputBinding = BindingBuilder.bind(input).to(queueExchange).with(AppConstants.RK_QUEUE_NO_SHOW);
        Binding deadBinding = BindingBuilder.bind(dead).to(deadLetterExchange)
                .with(QUEUE_APPOINTMENT_NO_SHOW_DLQ);
        return new Declarables(queueExchange, deadLetterExchange, input, dead, inputBinding, deadBinding);
    }

    @Bean
    public Queue consultationCompletedQueue() {
        return org.springframework.amqp.core.QueueBuilder.durable(QUEUE_CONSULTATION_COMPLETED).build();
    }

    @Bean
    public org.springframework.amqp.core.Binding bindingConsultationCompleted(Queue consultationCompletedQueue,
                                                TopicExchange consultationExchange) {
        return org.springframework.amqp.core.BindingBuilder
                .bind(consultationCompletedQueue)
                .to(consultationExchange)
                .with(ROUTING_KEY_CONSULTATION_COMPLETED);
    }

    @Bean
    public MessageConverter jsonMessageConverter() {
        return new Jackson2JsonMessageConverter();
    }
}
