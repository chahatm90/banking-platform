
package com.bank.transaction.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.reactive.function.client.WebClient;

@Configuration
public class WebClientConfig {

    @Value("${banking.core-service.base-url}")
    private String coreServiceBaseUrl;

    @Bean
    public WebClient bankingCoreWebClient(WebClient.Builder builder) {
        return builder
            .baseUrl(coreServiceBaseUrl)
            .defaultHeader("Content-Type", "application/json")
            .defaultHeader("Accept", "application/json")
            .build();
    }
}
